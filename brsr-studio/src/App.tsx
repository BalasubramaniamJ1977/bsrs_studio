import React, { useState, useEffect, useMemo, useRef } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { 
  Building2, 
  Settings, 
  Leaf, 
  Users, 
  ShieldCheck, 
  FileText, 
  Calculator, 
  BarChart3, 
  Search,
  Save,
  RotateCcw,
  Download,
  AlertTriangle,
  CheckCircle2,
  ChevronRight,
  Home,
  Bot,
  Upload,
  ArrowRight,
  TrendingUp,
  X,
  Plus,
  History,
  Clock,
  Target
} from 'lucide-react';
import { BRSR_DATA } from './constants';
import { BRSRSection, BRSRField } from './types';
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({ apiKey: process.env.GEMINI_API_KEY || '' });
import { saveDraftState, loadDraftState, syncGHGToReport, saveVersion, getVersions, DraftVersion } from './lib/state-utils';
import { processBRSRUpload } from './lib/csv-parser';
import { getReconciliationClass, validateReconciliation } from './lib/reconciliation';
import GHGCalculator from './components/GHGCalculator';
import ReportView from './components/ReportView';

import BenchmarkingView from './components/BenchmarkingView';
import MaterialityAssessment from './components/MaterialityAssessment';

export default function App() {
  const [currentSectionId, setCurrentSectionId] = useState<string | null>(null);
  const [currentFY, setCurrentFY] = useState('2024-25');
  const [formData, setFormData] = useState<Record<string, string>>({});
  const [searchQuery, setSearchQuery] = useState('');
  const [isAIPanelOpen, setIsAIPanelOpen] = useState(false);
  const [isGHGModalOpen, setIsGHGModalOpen] = useState(false);
  const [isReportViewOpen, setIsReportViewOpen] = useState(false);
  const [isBenchmarkingOpen, setIsBenchmarkingOpen] = useState(false);
  const [isMaterialityOpen, setIsMaterialityOpen] = useState(false);
  const [pinnedMetrics, setPinnedMetrics] = useState<string[]>([
    'P6-E07c', 'P6-E09h', 'P6-E03g', 'P6-E01j', // Environment
    'A-19c', 'P3-E11-1', 'P3-E11-2',           // Social
    'P1-E02-1', 'P1-E02-2'                     // Governance
  ]);
  const [isParsingPDF, setIsParsingPDF] = useState(false);
  const [isHistoryOpen, setIsHistoryOpen] = useState(false);
  const [versions, setVersions] = useState<DraftVersion[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const legacyFileInputRef = useRef<HTMLInputElement>(null);

  // Load state on mount
  useEffect(() => {
    const saved = loadDraftState(currentFY);
    if (saved) setFormData(saved);
    setVersions(getVersions(currentFY));
  }, [currentFY]);

  // Auto-save on change
  useEffect(() => {
    if (Object.keys(formData).length > 0) {
      saveDraftState(currentFY, formData);
    }
  }, [formData, currentFY]);

  const activeSection = useMemo(() => 
    BRSR_DATA.find(s => s.id === currentSectionId), 
    [currentSectionId]
  );

  const getSectionProgress = (section: BRSRSection) => {
    let filled = 0;
    let total = 0;
    section.questions.forEach((q, qIdx) => {
      q.fields.forEach(f => {
        total++;
        const key = `${section.id}__${qIdx}__${f.id}__${f.name.replace(/\s+/g, '_').slice(0, 40)}`;
        if (formData[key] && formData[key] !== 'na') filled++;
      });
    });
    return total === 0 ? 0 : Math.round((filled / total) * 100);
  };

  const globalProgress = useMemo(() => {
    let total = 0;
    let filled = 0;
    BRSR_DATA.forEach(section => {
      section.questions.forEach((q, qIdx) => {
        q.fields.forEach(f => {
          total++;
          const key = `${section.id}__${qIdx}__${f.id}__${f.name.replace(/\s+/g, '_').slice(0, 40)}`;
          if (formData[key] && formData[key] !== 'na') filled++;
        });
      });
    });
    return total === 0 ? 0 : Math.round((filled / total) * 100);
  }, [formData]);

  const handleFieldChange = (key: string, value: string) => {
    setFormData(prev => ({ ...prev, [key]: value }));
  };

  const handleSaveVersion = () => {
    saveVersion(currentFY, formData);
    setVersions(getVersions(currentFY));
    showToast("Report version snapshot created successfully.");
  };

  const handleRevert = (version: DraftVersion) => {
    if (window.confirm(`Revert to version from ${new Date(version.timestamp).toLocaleString()}? Current data will be replaced.`)) {
      setFormData(version.data);
      setIsHistoryOpen(false);
      showToast("Report reverted to past version.");
    }
  };

  const downloadTemplate = () => {
    const sectionA = BRSR_DATA.find(s => s.id === 'sec_a');
    if (!sectionA) return;

    let csvContent = 'FieldID,FieldName,Unit,Value\n';
    
    sectionA.questions.forEach(q => {
      q.fields.forEach(f => {
        csvContent += `"${f.id}","${f.name}","${f.unit || ''}",""\n`;
      });
    });

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', 'BRSR_SectionA_Template.csv');
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const handleCSVUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const text = await file.text();
    const rows = processBRSRUpload(text);
    
    // Simple demo mapping for CSV
    // This expects CSV rows to be [FieldID, Value]
    const newWeights: Record<string, string> = {};
    rows.forEach(row => {
      if (row.length < 2) return;
      const [id, val] = row;
      
      // Find matching field in any section
      BRSR_DATA.forEach(section => {
         section.questions.forEach((q, qIdx) => {
            const fIdx = q.fields.findIndex(f => f.id === id);
            if (fIdx !== -1) {
              const f = q.fields[fIdx];
              const key = `${section.id}__${qIdx}__${f.id}__${f.name.replace(/\s+/g, '_').slice(0, 40)}`;
              newWeights[key] = val;
            }
         });
      });
    });

    if (Object.keys(newWeights).length > 0) {
      setFormData(prev => ({ ...prev, ...newWeights }));
      showToast(`Imported ${Object.keys(newWeights).length} fields from CSV`);
    } else {
      showToast("No matching fields found in CSV. Use valid BRSR Field IDs.");
    }
  };

  const handleLegacyImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.type === 'application/pdf') {
       setIsParsingPDF(true);
       showToast("Gemini is reading the legacy PDF report... this takes ~5-10 seconds.");
       
       try {
         const reader = new FileReader();
         reader.readAsDataURL(file);
         reader.onload = async () => {
           const base64Data = (reader.result as string).split(',')[1];
           
           const prompt = `Extract the latest available values for Section A (General Disclosures) and Section B (Management and Process Disclosures) from this BRSR PDF report. 
           Focus on corporate identity, business activity description, and policy status.
           Return the data as a JSON object where the keys are the BRSR field IDs provided below and values are strings.
           Target IDs: ${BRSR_DATA.filter(s => s.id === 'sec_a' || s.id === 'sec_b').flatMap(s => s.questions.flatMap(q => q.fields.map(f => f.id))).join(', ')}.
           If a value is not found, exclude it from the JSON.
           Format strictly as JSON.`;

           const response = await ai.models.generateContent({
             model: "gemini-3-flash-preview",
             contents: [
               {
                 parts: [
                   { text: prompt },
                   { inlineData: { data: base64Data, mimeType: "application/pdf" } }
                 ]
               }
             ],
             config: {
               responseMimeType: "application/json",
             }
           });

           try {
              const extractedData = JSON.parse(response.text);
              const newWeights: Record<string, string> = {};
              let count = 0;

              Object.entries(extractedData).forEach(([id, val]) => {
                const rowId = id as string;
                const rowVal = String(val);

                BRSR_DATA.filter(s => s.id === 'sec_a' || s.id === 'sec_b').forEach(section => {
                  section.questions.forEach((q, qIdx) => {
                     const fIdx = q.fields.findIndex(f => f.id === rowId);
                     if (fIdx !== -1) {
                       const f = q.fields[fIdx];
                       const key = `${section.id}__${qIdx}__${f.id}__${f.name.replace(/\s+/g, '_').slice(0, 40)}`;
                       newWeights[key] = rowVal;
                       count++;
                     }
                  });
                });
              });

              if (count > 0) {
                setFormData(prev => ({ ...prev, ...newWeights }));
                showToast(`Gemini extracted ${count} fields from legacy PDF.`);
              } else {
                showToast("No matching Section A/B fields found in PDF.");
              }
           } catch (parseErr) {
              console.error("Gemini Response Parse Error:", parseErr);
              showToast("Error processing AI response. Try again.");
           } finally {
              setIsParsingPDF(false);
           }
         };
       } catch (err) {
         showToast("Failed to read PDF file.");
         setIsParsingPDF(false);
       }
       return;
    }

    const text = await file.text();
    const rows = processBRSRUpload(text);
    const newWeights: Record<string, string> = {};
    let count = 0;

    rows.forEach(row => {
      if (row.length < 2) return;
      const [id, val] = row;
      
      // Target only Section A and B as requested
      BRSR_DATA.filter(s => s.id === 'sec_a' || s.id === 'sec_b').forEach(section => {
         section.questions.forEach((q, qIdx) => {
            const fIdx = q.fields.findIndex(f => f.id === id);
            if (fIdx !== -1) {
              const f = q.fields[fIdx];
              const key = `${section.id}__${qIdx}__${f.id}__${f.name.replace(/\s+/g, '_').slice(0, 40)}`;
              newWeights[key] = val;
              count++;
            }
         });
      });
    });

    if (count > 0) {
      setFormData(prev => ({ ...prev, ...newWeights }));
      showToast(`Automatically pre-filled ${count} corporate & policy details from previous year report.`);
    } else {
      showToast("No matching Section A/B fields found. Ensure CSV uses standard BRSR IDs.");
    }
  };

  return (
    <div className="flex flex-col h-screen bg-bg-base text-[#1A1A1A] font-sans overflow-hidden">
      {/* Top Bar */}
      <header className="h-16 bg-white border-b border-[#E5E7EB] flex items-center px-8 gap-4 shrink-0 z-50">
        <button 
          className="flex items-center gap-3 text-left hover:opacity-80 transition-opacity"
          onClick={() => {
            setCurrentSectionId(null);
            setIsReportViewOpen(false);
            setIsBenchmarkingOpen(false);
            setIsGHGModalOpen(false);
            setIsHistoryOpen(false);
            setIsMaterialityOpen(false);
          }}
          title="Dashboard Home"
        >
          <div className="w-10 h-10 bg-primary rounded-lg flex items-center justify-center text-white font-bold text-lg shadow-sm">
            B
          </div>
          <div>
            <h1 className="text-lg font-semibold leading-tight tracking-tight">
              BRSR Studio
            </h1>
            <p className="text-[10px] text-[#6B7280] font-medium uppercase tracking-wider">
              ESG Reporting Platform • FY {currentFY}
            </p>
          </div>
        </button>

        <div className="ml-auto flex items-center gap-4">
          <div className="flex flex-col items-end mr-2">
            <span className="text-[10px] uppercase tracking-wider font-bold text-primary">Auto-Saved</span>
            <span className="text-[10px] text-[#6B7280]">Draft sync enabled</span>
          </div>

          <div className="flex items-center gap-1 border-l border-[#E5E7EB] pl-3 mr-1">
            <button 
              onClick={handleSaveVersion}
              className="p-2 text-[#6B7280] hover:text-emerald-600 hover:bg-emerald-50 rounded-lg transition-all"
              title="Save Version Snapshot"
            >
              <Save size={18} />
            </button>
            <button 
              onClick={() => setIsHistoryOpen(true)}
              className="p-2 text-[#6B7280] hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all relative"
              title="Version History"
            >
              <History size={18} />
              {versions.length > 0 && (
                <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-blue-500 rounded-full border-2 border-white"></span>
              )}
            </button>
          </div>

          <button 
            className="px-4 py-2 bg-white border border-[#D1D5DB] rounded-md text-xs font-semibold text-[#374151] hover:bg-gray-50 transition-colors shadow-sm"
            onClick={() => setIsReportViewOpen(true)}
          >
            Generate Report
          </button>
          <button 
            className="bg-[#1A1A1A] text-white text-xs font-semibold px-4 py-2 rounded-md flex items-center gap-2 transition-transform active:scale-95 shadow-md"
            onClick={() => setIsAIPanelOpen(!isAIPanelOpen)}
          >
            <Bot size={14} className="text-primary" />
            <span>Validate & Assistant</span>
          </button>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden relative">
        {/* Sidebar */}
        <aside className="w-[240px] bg-white border-r border-[#E5E7EB] flex flex-col shrink-0">
          <div className="p-4 border-b border-[#E5E7EB]">
            <button 
              onClick={() => {
                setCurrentSectionId(null);
                setIsReportViewOpen(false);
                setIsBenchmarkingOpen(false);
                setIsGHGModalOpen(false);
                setIsHistoryOpen(false);
                setIsMaterialityOpen(false);
              }}
              className={`flex items-center gap-2 w-full px-3 py-2 text-sm font-bold bg-white hover:bg-gray-50 rounded-lg transition-colors border ${currentSectionId === null ? 'border-primary text-primary' : 'border-gray-200 text-gray-700'} mb-4`}
            >
              <Home size={16} />
              <span>Dashboard Home</span>
            </button>
            <h3 className="text-[10px] font-bold text-[#9CA3AF] uppercase tracking-widest mb-4">
              Main Sections
            </h3>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" size={13} />
              <input 
                type="text" 
                placeholder="Search..."
                className="w-full pl-9 pr-4 py-1.5 bg-[#F9FAFB] border border-[#E5E7EB] rounded-md text-xs focus:outline-none focus:border-primary transition-colors"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
          </div>

          <nav className="flex-1 overflow-y-auto py-2">
            {BRSR_DATA.map((section) => {
              const progress = getSectionProgress(section);
              const isActive = currentSectionId === section.id;
              return (
                <button
                  key={section.id}
                  onClick={() => setCurrentSectionId(section.id)}
                  className={`w-full flex items-center gap-3 px-6 py-3.5 transition-all duration-150 relative ${
                    isActive 
                      ? 'bg-[#F3F4F6] text-[#111827] font-semibold border-r-4 border-primary' 
                      : 'text-[#6B7280] hover:bg-gray-50 font-medium'
                  }`}
                >
                  <span className={`text-sm ${isActive ? 'text-primary' : 'text-gray-400'}`}>
                    {section.icon}
                  </span>
                  <div className="flex-1 text-left min-w-0">
                    <h4 className="text-[13px] truncate leading-tight tracking-tight">
                      {section.section}: {section.name.split(' ')[0]}
                    </h4>
                  </div>
                  {progress === 100 && <CheckCircle2 size={12} className="text-primary" />}
                </button>
              );
            })}
          </nav>

          <div className="p-6 bg-[#F9FAFB] border-t border-[#E5E7EB] space-y-4">
            <div>
              <div className="flex justify-between items-end mb-2">
                 <span className="text-[11px] text-[#4B5563] font-medium tracking-tight">Reporting Progress</span>
                 <span className="text-[11px] font-bold text-primary">{globalProgress}%</span>
              </div>
              <div className="w-full bg-[#E5E7EB] h-1.5 rounded-full overflow-hidden">
                 <div 
                   className="h-full bg-primary transition-all duration-1000 ease-out" 
                   style={{ width: `${globalProgress}%` }} 
                 />
              </div>
            </div>
            
            <div className="space-y-1.5">
              <label className="text-[10px] font-bold text-[#9CA3AF] uppercase tracking-widest block px-1">
                Financial Year
              </label>
              <div className="flex gap-1.5">
                {['2024-25', '2023-24'].map(fy => (
                  <button
                    key={fy}
                    onClick={() => setCurrentFY(fy)}
                    className={`flex-1 py-1.5 rounded text-[10px] font-bold border transition-all ${
                      currentFY === fy 
                        ? 'bg-[#1A1A1A] border-[#1A1A1A] text-white' 
                        : 'bg-white border-[#E5E7EB] text-gray-500 hover:border-gray-400'
                    }`}
                  >
                    {fy}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </aside>

        {/* Main Content */}
        <main className="flex-1 overflow-y-auto relative flex flex-col">
          <AnimatePresence mode="wait">
            {!activeSection ? (
              <motion.div 
                key="dashboard"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                className="p-8 max-w-5xl mx-auto w-full"
              >
                <div className="mb-12 text-center">
                  <h1 className="text-5xl font-bold tracking-tight mb-4 leading-tight text-[#111827]">
                    Welcome to <span className="text-primary">BRSR Studio</span>
                  </h1>
                  <p className="text-[#6B7280] text-lg max-w-2xl mx-auto leading-relaxed font-medium">
                    SEBI-aligned Business Responsibility & Sustainability Reporting framework. 
                    Simplified data collection, automated GHG calculation, and audit-ready outputs.
                  </p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
                   {/* Summary Stat Cards */}
                   <div className="bg-white border border-[#E5E7EB] rounded-xl p-5 shadow-sm">
                      <div className="text-[#9CA3AF] uppercase tracking-widest text-[10px] font-bold mb-1">Overall Completion</div>
                      <div className="text-3xl font-bold text-primary truncate">{globalProgress}%</div>
                   </div>
                   <div className="bg-white border border-[#E5E7EB] rounded-xl p-5 shadow-sm">
                      <div className="text-[#9CA3AF] uppercase tracking-widest text-[10px] font-bold mb-1">Financial Year</div>
                      <div className="text-3xl font-bold text-[#111827] truncate">{currentFY}</div>
                   </div>
                   <div className="bg-white border border-[#E5E7EB] rounded-xl p-5 shadow-sm">
                      <div className="text-[#9CA3AF] uppercase tracking-widest text-[10px] font-bold mb-1">Sections Started</div>
                      <div className="text-3xl font-bold text-blue-600 truncate">
                        {BRSR_DATA.filter(s => getSectionProgress(s) > 0).length} / {BRSR_DATA.length}
                      </div>
                   </div>
                </div>

                {/* Dashboard Metrics */}
                <div className="space-y-6 mb-20 px-1">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold uppercase tracking-widest text-[#111827] flex items-center gap-2">
                       <BarChart3 size={16} className="text-primary" />
                       ESG Live Performance
                    </h3>
                    <div className="flex gap-2">
                       <select 
                         className="text-[10px] font-bold bg-white border border-[#E5E7EB] rounded px-2 py-1 outline-none focus:border-primary"
                         onChange={(e) => {
                           if (e.target.value && !pinnedMetrics.includes(e.target.value)) {
                             setPinnedMetrics([...pinnedMetrics, e.target.value]);
                           }
                         }}
                         value=""
                       >
                         <option value="">+ Add Metric to Dashboard</option>
                         {BRSR_DATA.flatMap(s => s.questions.flatMap(q => q.fields)).map(f => (
                           <option key={f.id} value={f.id}>{f.name}</option>
                         ))}
                       </select>
                    </div>
                  </div>
                  
                  <div className="space-y-10">
                    {/* Environmental KPIs */}
                    <div className="space-y-3">
                      <div className="flex items-center gap-2 text-[10px] font-bold text-emerald-600 uppercase tracking-widest pl-1">
                        <Leaf size={12} />
                        Environment Metrics
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                        {['P6-E07c', 'P6-E09h', 'P6-E03g', 'P6-E01j'].map(metricId => {
                          const field = BRSR_DATA.flatMap(s => s.questions.flatMap(q => q.fields)).find(f => f.id === metricId);
                          const valueEntry = Object.entries(formData).find(([key]) => key.includes(`__${metricId}__`));
                          const value = valueEntry ? valueEntry[1] : '0';
                          if (!field) return null;
                          return (
                            <div key={metricId} className="bg-white border border-[#E5E7EB] rounded-xl p-5 shadow-sm hover:border-emerald-500 transition-all">
                              <p className="text-[10px] font-bold text-[#9CA3AF] uppercase mb-1 truncate pr-4 tracking-tight">{field.name}</p>
                              <div className="flex items-baseline gap-1.5">
                                <span className="text-2xl font-bold text-[#111827]">{value}</span>
                                <span className="text-[10px] font-bold text-[#6B7280] uppercase opacity-60 tracking-wider font-mono">{field.unit}</span>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>

                    {/* Social KPIs */}
                    <div className="space-y-3">
                      <div className="flex items-center gap-2 text-[10px] font-bold text-blue-600 uppercase tracking-widest pl-1">
                        <Users size={12} />
                        Social Performance
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                        {['A-19c', 'P3-E11-1', 'P3-E11-2'].map(metricId => {
                          const field = BRSR_DATA.flatMap(s => s.questions.flatMap(q => q.fields)).find(f => f.id === metricId);
                          const valueEntry = Object.entries(formData).find(([key]) => key.includes(`__${metricId}__`));
                          const value = valueEntry ? valueEntry[1] : '0';
                          if (!field) return null;
                          return (
                            <div key={metricId} className="bg-white border border-[#E5E7EB] rounded-xl p-5 shadow-sm hover:border-blue-500 transition-all">
                              <p className="text-[10px] font-bold text-[#9CA3AF] uppercase mb-1 truncate pr-4 tracking-tight">{field.name}</p>
                              <div className="flex items-baseline gap-1.5">
                                <span className="text-2xl font-bold text-[#111827]">{value}</span>
                                <span className="text-[10px] font-bold text-[#6B7280] uppercase opacity-60 tracking-wider font-mono">{field.unit}</span>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>

                    {/* Governance KPIs */}
                    <div className="space-y-3">
                      <div className="flex items-center gap-2 text-[10px] font-bold text-amber-600 uppercase tracking-widest pl-1">
                        <ShieldCheck size={12} />
                        Governance & Ethics
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {['P1-E02-1', 'P1-E02-2'].map(metricId => {
                          const field = BRSR_DATA.flatMap(s => s.questions.flatMap(q => q.fields)).find(f => f.id === metricId);
                          const valueEntry = Object.entries(formData).find(([key]) => key.includes(`__${metricId}__`));
                          const value = valueEntry ? valueEntry[1] : '0';
                          if (!field) return null;
                          return (
                            <div key={metricId} className="bg-white border border-[#E5E7EB] rounded-xl p-5 shadow-sm hover:border-amber-500 transition-all">
                              <p className="text-[10px] font-bold text-[#9CA3AF] uppercase mb-1 truncate pr-4 tracking-tight">{field.name}</p>
                              <div className="flex items-baseline gap-1.5">
                                <span className="text-2xl font-bold text-[#111827]">{value}</span>
                                <span className="text-[10px] font-bold text-[#6B7280] uppercase opacity-60 tracking-wider font-mono">{field.unit}</span>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-20">
                  <div className="bg-[#1A1A1A] text-white rounded-2xl p-6 flex flex-col justify-between relative overflow-hidden h-64 border border-gray-800">
                    <div className="absolute top-0 right-0 p-8 opacity-10 rotate-12">
                      <Calculator size={100} />
                    </div>
                    <div className="relative z-10">
                      <h3 className="text-xl font-bold mb-2">GHG Engine</h3>
                      <p className="text-gray-400 text-xs mb-6 leading-relaxed font-medium">
                        Automated Scope 1 & 2 emissions calculation with high precision sync.
                      </p>
                    </div>
                    <button 
                      className="bg-primary hover:bg-[#059669] text-white w-full py-2.5 rounded-lg text-sm font-bold transition-all flex items-center justify-center gap-2 relative z-10"
                      onClick={() => setIsGHGModalOpen(true)}
                    >
                      Launch Calculator
                    </button>
                  </div>

                  <div className="bg-white border-2 border-[#E5E7EB] rounded-2xl p-6 flex flex-col justify-between h-64 shadow-sm group hover:border-blue-500 transition-all cursor-pointer" onClick={() => setIsBenchmarkingOpen(true)}>
                    <div>
                      <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center mb-4">
                        <TrendingUp size={20} />
                      </div>
                      <h3 className="font-bold text-lg mb-2 text-[#111827]">Peer Benchmarking</h3>
                      <p className="text-xs text-[#6B7280] leading-relaxed font-medium">
                        Compare your ESG performance against industry peers and visualize your market position.
                      </p>
                    </div>
                    <button 
                      className="text-[10px] font-bold text-blue-600 flex items-center gap-1 group-hover:gap-2 transition-all uppercase"
                    >
                      Compare Now <ArrowRight size={10} />
                    </button>
                  </div>

                  <div className="bg-white border-2 border-[#E5E7EB] rounded-2xl p-6 flex flex-col justify-between h-64 shadow-sm cursor-pointer group hover:border-purple-500 transition-all" onClick={() => {
                        const sampleData: Record<string, string> = {
                          // Section A
                          'sec_a__0__A-01__Corporate_Identity_Number': 'L12345MH2024PLC123456',
                          'sec_a__0__A-02__Entity_Name': 'Kirloskar Industries Ltd',
                          'sec_a__0__A-03__Year_of_Incorporation': '1945',
                          'sec_a__0__A-04__Registered_Office_Address': 'Pride Kumar Senate, Senapati Bapat Road, Pune 411016',
                          'sec_a__0__A-05__Corporate_Address': 'Pride Kumar Senate, Senapati Bapat Road, Pune 411016',
                          'sec_a__0__A-06__Email': 'investorrelations@kirloskar.com',
                          'sec_a__0__A-07__Telephone': '020-29704307',
                          'sec_a__0__A-08__Website': 'www.kirloskarindustries.com',
                          'sec_a__0__A-09__Financial_Year': '2023-24',
                          'sec_a__0__A-10__Stock_Exchange(s)': 'BSE, NSE',
                          'sec_a__0__A-11__Paid-up_Capital': '97090000',
                          'sec_a__0__A-12a__Contact_Person_Name': 'Mr. Ashwini Mali',
                          'sec_a__0__A-12c__Contact_Email': 'ashwini.mali@kirloskar.com',
                          'sec_a__0__A-13__Reporting_Boundary': 'Standalone',
                          
                          'sec_a__1__A-16a__Main_Business_Activity': 'Manufacturing & Real Estate',
                          'sec_a__1__A-16b__Sub_Business_Activity': 'Iron & Steel Castings, Property Development',
                          'sec_a__1__A-16c__Activity_Turnover_%': '100',
                          'sec_a__1__A-17a__Main_Product_/_Service': 'Iron Castings',
                          'sec_a__1__A-17b__NIC_Code_(2008)': '24101',
                          'sec_a__1__A-17c__Product_Turnover_%': '92',

                          'sec_a__2__A-18a__National_Plants': '2',
                          'sec_a__2__A-18b__National_Offices': '1',
                          'sec_a__2__A-19a__National_States_Served': '12',
                          'sec_a__2__A-19c__Export_Contribution_%': '4',
                          'sec_a__2__A-19d__Customer_Types_Brief': 'B2B - Automotive, Power, Agriculture',

                          'sec_a__3__A-20-01__Male_Perm._Employees': '1200',
                          'sec_a__3__A-20-02__Female_Perm._Employees': '350',
                          'sec_a__3__A-20-03__Total_Perm._Employees': '1550',
                          'sec_a__3__A-20-07__Male_Perm._Workers': '800',
                          'sec_a__3__A-20-08__Female_Perm._Workers': '150',
                          'sec_a__3__A-20-09__Total_Perm._Workers': '950',
                          'sec_a__3__A-21a__Women_on_Board_(%)': '28.5',
                          'sec_a__3__A-21b__Women_in_KMP_(%)': '14.2',
                          'sec_a__3__A-22a__Employee_Turnover_(%)': '6.4',

                          'sec_a__4__A-23a__Total_Subsidiaries': '4',
                          'sec_a__4__A-23b__Associate_Companies': '1',
                          'sec_a__4__A-23c__Joint_Ventures': '0',

                          'sec_a__5__A-24a__CSR_Applicable?': 'Yes',
                          'sec_a__5__A-24b__Turnover_(INR)': '15450000000',
                          'sec_a__5__A-24c__Net_Worth_(INR)': '62240000000',

                          // Section B
                          'sec_b__0__B-01a-P1__P1_Policy_Coverage': 'Yes',
                          'sec_b__0__B-01a-P2__P2_Policy_Coverage': 'Yes',
                          'sec_b__0__B-01a-P3__P3_Policy_Coverage': 'Yes',
                          'sec_b__0__B-01a-P4__P4_Policy_Coverage': 'Yes',
                          'sec_b__0__B-01a-P5__P5_Policy_Coverage': 'No',
                          'sec_b__0__B-01a-P6__P6_Policy_Coverage': 'Yes',
                          'sec_b__0__B-01a-P7__P7_Policy_Coverage': 'Yes',
                          'sec_b__0__B-01a-P8__P8_Policy_Coverage': 'Yes',
                          'sec_b__0__B-01a-P9__P9_Policy_Coverage': 'Yes',
                          'sec_b__0__B-01b-P1__P1_Board_Approved': 'Yes',
                          'sec_b__0__B-01b-P2__P2_Board_Approved': 'Yes',
                          'sec_b__0__B-01b-P3__P3_Board_Approved': 'Yes',
                          'sec_b__0__B-01b-P6__P6_Board_Approved': 'Yes',
                          'sec_b__0__B-01c__Policy_Web_Link': 'https://kirloskarindustries.com/investors/codes-policies',
                          'sec_b__0__B-02__Translated_to_Procedures': 'Yes',
                          'sec_b__0__B-03__Value_Chain_Coverage': 'Yes',
                          'sec_b__1__B-08__Highest_Authority_Discl.': 'Board of Directors',
                          'sec_b__1__B-08a__ESG_Lead_Name': 'Mr. Ashwini Mali',
                          'sec_b__1__B-09b__Committee_Name_&_Roles': 'ESG & CSR Committee',
                          'sec_b__1__B-10a__Principle_Review_Freq': 'Quarterly',
                          'sec_b__1__B-11a__Assessment_Agency': 'Internal Audit Team',
                          'sec_a__6__A-25-01__Communities_Mechanism': 'Yes',
                          'sec_a__6__A-25-04__Investors_Mechanism': 'Yes',
                          'sec_a__6__A-25-07__Employees_Mechanism': 'Yes',
                          'sec_a__6__A-25-10__Customers_Mechanism': 'Yes',

                          // Principle performance
                          'p1__0__P1-E01-1__Policy_Adopted': 'Yes',
                          'p1__0__P1-E01-2__Awareness_Programs': '12',
                          'p1__1__P1-E02-1__Total_Fines_(INR)': '0',
                          'p1__1__P1-E02-2__Cases_Count': '0',
                          'p2__0__P2-E01-1__R&D_Env_Inv._(%)': '1.5',
                          'p2__0__P2-E02__Sustainable_Sourcing_(%)': '42',
                          'p3__1__P3-E11-1__Employee_LTIFR': '0.12',
                          'p3__1__P3-E11-2__Fatalities_Count': '0',
                          'p3__1__P3-E11-4__Safety_Training_(%)': '98',
                          'p3__2__P3-E08e__Skill_Training_(%)': '85',
                          'p5__0__P5-E01__Human_Rights_Training_(%)': '100',
                          'p6__0__P6-E01c__Renewable_Energy_(GJ)': '12500',
                          'p6__0__P6-E01j__Total_Energy_(GJ)': '48200',
                          'p6__1__P6-E03g__Water_Consumption': '32400',
                          'p6__2__P6-E07a__Scope_1_Emissions': '245.5',
                          'p6__2__P6-E07b__Scope_2_Emissions': '120.2',
                          'p6__2__P6-E07c__Total_Scope_1+2': '365.7',
                          'p6__3__P6-E09h__Total_Waste_Generated': '1240',
                          'p6__3__P6-E09i__Total_Waste_Recycled': '980',
                          'p9__0__P9-E01-1__Grievance_Mechanism': 'Yes',
                          'p9__1__P9-E04-1__Product_Information_Discl.': 'Yes',
                        };
                        setFormData(prev => ({ ...prev, ...sampleData }));
                        showToast("Report populated with complete regulatory sample data.");
                      }}
                    >
                      <div>
                        <div className="w-10 h-10 rounded-xl bg-purple-50 text-purple-600 flex items-center justify-center mb-4">
                          <CheckCircle2 size={20} />
                        </div>
                        <h3 className="font-bold text-lg mb-2 text-[#111827]">Quick Data Fill</h3>
                        <p className="text-xs text-[#6B7280] leading-relaxed font-medium">
                          Populate the report with sample ESG data to test the output format and validation logic.
                        </p>
                      </div>
                      <div className="text-[10px] font-bold text-purple-600 flex items-center gap-1 group-hover:gap-2 transition-all uppercase">
                        Fill Sample Data <ArrowRight size={10} />
                      </div>
                    </div>

                  <div 
                    className={`bg-white border-2 rounded-2xl p-6 flex flex-col justify-between h-64 cursor-pointer group transition-all shadow-sm ${isParsingPDF ? 'border-primary bg-primary-lt opacity-80 pointer-events-none' : 'border-[#E5E7EB] hover:border-primary'}`}
                    onClick={() => !isParsingPDF && legacyFileInputRef.current?.click()}
                  >
                    <div>
                      <div className={`w-10 h-10 rounded-xl flex items-center justify-center mb-4 transition-colors ${isParsingPDF ? 'bg-primary text-white animate-spin' : 'bg-blue-50 text-blue-600 group-hover:bg-blue-600 group-hover:text-white'}`}>
                        {isParsingPDF ? <RotateCcw size={20} /> : <FileText size={20} />}
                      </div>
                      <h3 className="font-bold text-lg mb-2 text-[#111827]">
                        {isParsingPDF ? 'Processing AI Data...' : 'Import Legacy Report'}
                      </h3>
                      <p className="text-xs text-[#6B7280] leading-relaxed font-medium">
                        {isParsingPDF 
                          ? 'Gemini 3 Flash is analysing your document structure to extract BRSR disclosures. Please wait.'
                          : 'Upload last year\'s BRSR (PDF or CSV) to automatically pre-fill corporate info, policies, and boundary details (Section A & B).'}
                      </p>
                    </div>
                    <div className={`text-[10px] font-bold flex items-center gap-1 group-hover:gap-2 transition-all ${isParsingPDF ? 'text-primary' : 'text-blue-600'}`}>
                      {isParsingPDF ? 'GEMINI IS THINKING' : 'SELECT REPORT PDF / CSV'} <ArrowRight size={10} />
                    </div>
                    <input 
                       type="file" 
                       className="hidden" 
                       ref={legacyFileInputRef} 
                       accept=".csv,.pdf" 
                       onChange={handleLegacyImport}
                    />
                  </div>

                  <div className="bg-white border-2 border-[#E5E7EB] rounded-2xl p-6 flex flex-col justify-between h-64 shadow-sm group hover:border-indigo-500 transition-all cursor-pointer" onClick={() => setIsMaterialityOpen(true)}>
                    <div>
                      <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mb-4">
                        <Target size={20} />
                      </div>
                      <h3 className="font-bold text-lg mb-2 text-[#111827]">Materiality Assessment</h3>
                      <p className="text-xs text-[#6B7280] leading-relaxed font-medium">
                        Identify and score material topics on the impact matrix. Push directly to Disclosure A-26.
                      </p>
                    </div>
                    <button 
                      className="text-[10px] font-bold text-indigo-600 flex items-center gap-1 group-hover:gap-2 transition-all uppercase"
                    >
                      Start Assessment <ArrowRight size={10} />
                    </button>
                  </div>

                  <div 
                    className="bg-white border-2 border-dashed border-[#E5E7EB] rounded-2xl p-6 flex flex-col items-center justify-center text-center group hover:border-primary transition-all h-64 cursor-pointer shadow-sm"
                    onClick={() => fileInputRef.current?.click()}
                  >
                     <div className="w-12 h-12 rounded-full bg-[#F9FAFB] flex items-center justify-center text-gray-400 mb-4 group-hover:bg-primary-lt group-hover:text-primary transition-colors">
                        <Upload size={20} />
                     </div>
                     <h3 className="font-bold text-sm mb-1 text-[#111827]">Bulk Data Ingest</h3>
                     <p className="text-xs text-[#6B7280] max-w-[200px] font-medium leading-relaxed mb-4">
                       Import ESG metrics across all principles from your ERP/HR systems.
                     </p>

                     <button 
                       className="flex items-center gap-2 px-3 py-1.5 bg-gray-50 rounded-lg text-[10px] font-bold text-gray-500 hover:text-primary hover:bg-primary-lt transition-colors z-10" 
                       onClick={(e) => { 
                         e.stopPropagation(); 
                         downloadTemplate(); 
                       }}
                     >
                        <Download size={12} />
                        DOWNLOAD SEC A TEMPLATE
                     </button>
                     
                     <input 
                       type="file" 
                       className="hidden" 
                       ref={fileInputRef} 
                       accept=".csv" 
                       onChange={handleCSVUpload}
                     />
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-20">
                  <div className="space-y-4">
                    <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 flex items-center gap-2">
                       <ArrowRight size={14} className="text-primary" />
                       Actionable Insights
                    </h3>
                    {BRSR_DATA.map((section) => {
                      const prog = getSectionProgress(section);
                      if (prog < 100) {
                        return (
                          <button 
                            key={section.id}
                            onClick={() => setCurrentSectionId(section.id)}
                            className="w-full flex items-center gap-4 bg-white border border-[#E5E3DC] p-4 rounded-xl hover:border-primary transition-all text-left shadow-sm group"
                          >
                            <div className="w-10 h-10 rounded-lg bg-gray-50 flex items-center justify-center text-xl group-hover:bg-primary-lt transition-colors">
                              {section.icon}
                            </div>
                            <div className="flex-1">
                              <h4 className="font-bold text-sm">{section.name}</h4>
                              <p className="text-[10px] text-gray-400 mt-0.5 font-medium uppercase tracking-tight">{prog}% complete • {section.total} total metrics</p>
                            </div>
                            <ChevronRight size={16} className="text-gray-300 transition-transform group-hover:translate-x-1" />
                          </button>
                        );
                      }
                      return null;
                    }).slice(0, 3)}
                  </div>
                </div>
              </motion.div>
            ) : (
              <motion.div 
                key={activeSection.id}
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="flex flex-col flex-1 h-full"
              >
                {/* Section Header */}
                <div className="sticky top-0 z-20 p-8 pb-5 shrink-0 bg-white border-b-2 border-primary-lt">
                  <div className="flex items-center justify-between mb-1">
                    <div className="flex items-center gap-3">
                      <span className="text-2xl">{activeSection.icon}</span>
                      <h2 className="text-xl font-bold text-[#111827] tracking-tight">{activeSection.section}: {activeSection.name}</h2>
                    </div>
                    <div className="flex items-center gap-2">
                       <span className="px-2 py-1 bg-[#EEF2FF] text-[#4338CA] text-[10px] font-bold rounded uppercase tracking-wider">
                         Audit Traceability Enabled
                       </span>
                    </div>
                  </div>
                  <p className="text-sm text-[#6B7280] font-medium opacity-80">
                    Compliance with SEBI Guidelines 3.2.2 (Traceability & Precision)
                  </p>
                </div>

                {/* Form Area */}
                <div className="flex-1 overflow-y-auto p-8 space-y-12 pb-32 bg-white">
                  {activeSection.questions.map((q, qIdx) => (
                    <div key={qIdx} className="space-y-6">
                      <div className="question-header border-none shadow-none px-0">
                        <h3 className="text-sm font-semibold text-[#111827] flex gap-3 items-start">
                          <span className="text-primary font-bold min-w-[20px]">{qIdx + 1}.</span>
                          <span className="leading-relaxed">{q.question}</span>
                        </h3>
                      </div>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-x-12 gap-y-8">
                        {q.fields.map(f => {
                          const key = `${activeSection.id}__${qIdx}__${f.id}__${f.name.replace(/\s+/g, '_').slice(0, 40)}`;
                          const value = formData[key] || '';
                          
                          // Reconciliation check
                          let reconciliationError = '';
                          if (f.id === 'A-18-03') {
                            const maleVal = parseFloat(formData[`sec_a__7__A-18-01__Employee/Worker_Count_–_Permanent_Empl`] || '0');
                            const femaleVal = parseFloat(formData[`sec_a__7__A-18-02__Employee/Worker_Count_–_Permanent_Empl`] || '0');
                            const totalVal = parseFloat(value || '0');
                            const rec = validateReconciliation(totalVal, [maleVal, femaleVal]);
                            if (!rec.isValid) reconciliationError = `⚠ Reconciliation Error: Subtotals (${rec.sum}) do not match Total (${totalVal})`;
                          }
                          
                          const inputClassName = `w-full px-3 py-2 bg-[#F9FAFB] border border-[#D1D5DB] rounded text-sm font-medium focus:outline-none focus:border-primary focus:ring-4 focus:ring-primary-lt transition-all font-mono placeholder:text-gray-300 ${
                            reconciliationError ? 'reconciliation-error border-2' : ''
                          }`;

                          return (
                            <div key={f.id} className="flex flex-col gap-1.5">
                              <label className="text-xs font-semibold text-[#374151] flex items-center gap-2">
                                {f.name}
                                <span className={`text-[9px] px-1.5 py-0.5 rounded-full font-bold uppercase tracking-tighter ${
                                  f.indicator === 'Mandatory' ? 'bg-blue-50 text-blue-600' :
                                  'bg-green-50 text-green-600'
                                }`}>
                                  {f.indicator.slice(0, 3)}
                                </span>
                              </label>
                              
                              <div className="flex gap-2 relative">
                                {f.type === 'Dropdown' ? (
                                  <select className={inputClassName} value={value} onChange={(e) => handleFieldChange(key, e.target.value)}>
                                    <option value="">Select option</option>
                                    {f.unit.split('/').map(opt => <option key={opt} value={opt.trim()}>{opt.trim()}</option>)}
                                    <option value="na">N/A</option>
                                  </select>
                                ) : (
                                  <div className="relative flex-1 flex items-center">
                                    {value === 'na' ? (
                                      <div className={`${inputClassName} flex items-center justify-center bg-gray-50 text-gray-400 italic`}>
                                        Not Applicable
                                      </div>
                                    ) : (
                                      <input 
                                        type={f.type === 'Number' ? 'number' : 'text'}
                                        className={inputClassName}
                                        placeholder={f.unit || "..."}
                                        value={value}
                                        onChange={(e) => handleFieldChange(key, e.target.value)}
                                      />
                                    )}
                                  </div>
                                )}
                                <button 
                                  className={`shrink-0 px-2 py-1 text-[10px] uppercase font-bold rounded border transition-colors focus:outline-none ${value === 'na' ? 'bg-gray-800 text-white border-gray-800 shadow-inner' : 'bg-white text-gray-500 border-gray-200 hover:bg-gray-50 hover:text-gray-900 shadow-sm'}`}
                                  onClick={(e) => {
                                    e.preventDefault();
                                    handleFieldChange(key, value === 'na' ? '' : 'na');
                                  }}
                                  title="Toggle Not Applicable"
                                >
                                  N/A
                                </button>
                                <button className="audit-btn shrink-0" title="View Evidence" onClick={(e) => e.preventDefault()}>📎</button>
                                
                                {f.source === 'GHG_ENGINE' && (
                                  <div className="absolute -bottom-5 left-0 flex items-center gap-1.5">
                                    <span className="text-[10px] px-1.5 py-0.5 bg-[#ECFDF5] text-[#065F46] rounded leading-none font-bold">⚗️ GHG ENGINE SYNCED</span>
                                    <span className="text-[10px] text-[#9CA3AF] leading-none">Source: {f.audit_ref || 'CALC-AUTO'}</span>
                                  </div>
                                )}
                              </div>
                              {reconciliationError && <p className="text-[10px] font-bold text-[#B91C1C] mt-1">{reconciliationError}</p>}
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Bottom Section Nav */}
                <footer className="px-8 py-4 border-t border-[#E5E7EB] bg-[#F9FAFB] shrink-0 z-40 flex justify-between items-center">
                  <div className="flex gap-8">
                    <div className="flex items-center gap-2">
                       <div className="w-2 h-2 rounded-full bg-primary animate-pulse"></div>
                       <span className="text-[11px] text-[#4B5563] font-semibold">Active FY: {currentFY}</span>
                    </div>
                    <div className="flex items-center gap-2">
                       <div className="w-2 h-2 rounded-full bg-blue-500"></div>
                       <span className="text-[11px] text-[#4B5563] font-semibold">Traceability: Level 3 (Full Lineage)</span>
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-4">
                     <button 
                       onClick={() => {
                          const idx = BRSR_DATA.findIndex(s => s.id === currentSectionId);
                          if (idx < BRSR_DATA.length - 1) setCurrentSectionId(BRSR_DATA[idx+1].id);
                          else setCurrentSectionId(null);
                       }}
                       className="bg-[#1A1A1A] text-white px-6 py-2 rounded-md text-xs font-bold hover:bg-black transition-all"
                     >
                       Next Section
                     </button>
                     <span className="text-[10px] text-[#9CA3AF] italic uppercase font-medium">Greneurth Engine v2.4.1-Stable</span>
                  </div>
                </footer>
              </motion.div>
            )}
          </AnimatePresence>
          
          {/* AI Panel Side Drawer */}
          <AnimatePresence>
            {isAIPanelOpen && (
              <>
                <motion.div 
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  onClick={() => setIsAIPanelOpen(false)}
                  className="fixed inset-0 bg-black/20 backdrop-blur-[2px] z-50 lg:hidden"
                />
                <motion.div 
                  initial={{ x: '100%' }}
                  animate={{ x: 0 }}
                  exit={{ x: '100%' }}
                  transition={{ type: 'spring', damping: 25, stiffness: 200 }}
                  className="fixed right-0 top-16 bottom-0 w-80 bg-white border-l border-[#E5E7EB] shadow-2xl z-[60] flex flex-col"
                >
                  <div className="p-6 bg-white border-b border-[#E5E7EB] flex items-center justify-between">
                     <div className="flex items-center gap-3">
                        <Bot className="text-primary" size={20} />
                        <h3 className="font-bold text-lg tracking-tight text-[#111827]">Assistant</h3>
                     </div>
                     <button onClick={() => setIsAIPanelOpen(false)} className="p-1 hover:bg-gray-100 rounded-full transition-colors text-gray-400">
                        <X size={16} />
                     </button>
                  </div>
                  <div className="flex-1 overflow-y-auto p-6 space-y-6">
                     <div className="bg-[#F9FAFB] rounded-xl p-4 border border-[#E5E7EB]">
                        <p className="text-[10px] font-bold text-[#9CA3AF] uppercase tracking-widest mb-2">Platform Insight</p>
                        <p className="text-[13px] text-[#4B5563] leading-relaxed font-medium italic">
                          "I can help you draft narrative disclosures based on your quantitative data. Navigate to a text field and click <strong>Draft</strong>."
                        </p>
                     </div>
                     
                     <div className="space-y-3">
                        <p className="text-[10px] font-bold text-[#9CA3AF] uppercase tracking-widest px-1">Quick Tools</p>
                        <button className="w-full text-left p-3 rounded-md border border-[#E5E7EB] hover:border-primary hover:bg-[#F3F4F6] transition-all flex items-center gap-3 group">
                           <ShieldCheck size={16} className="text-primary" />
                           <span className="text-sm font-semibold text-[#374151]">Compliance Validation</span>
                        </button>
                        <button className="w-full text-left p-3 rounded-md border border-[#E5E7EB] hover:border-primary hover:bg-[#F3F4F6] transition-all flex items-center gap-3">
                           <Search size={16} className="text-blue-600" />
                           <span className="text-sm font-semibold text-[#374151]">Gap Analysis</span>
                        </button>
                        <button className="w-full text-left p-3 rounded-md border border-[#E5E7EB] hover:border-primary hover:bg-[#F3F4F6] transition-all flex items-center gap-3">
                           <FileText size={16} className="text-purple-600" />
                           <span className="text-sm font-semibold text-[#374151]">Evidence Map</span>
                        </button>
                     </div>

                     <div className="p-4 bg-[#1A1A1A] rounded-xl text-white">
                        <div className="flex items-center gap-3 mb-3">
                           <AlertTriangle size={18} className="text-primary" />
                           <h4 className="text-[10px] font-bold uppercase tracking-widest">Anomalies Detected</h4>
                        </div>
                        <div className="space-y-4 opacity-100">
                           <div className="text-[11px] leading-relaxed">
                              <p className="font-bold text-primary mb-1 uppercase tracking-wider">LTIFR Mismatch</p>
                              <p className="text-gray-400 font-medium font-mono">Reported 0 LTIFR but 1 fatality in Principle 3. Please review.</p>
                           </div>
                           <div className="h-px bg-[#374151]" />
                           <div className="text-[11px] leading-relaxed">
                              <p className="font-bold text-primary mb-1 uppercase tracking-wider">Growth Outlier</p>
                              <p className="text-gray-400 font-medium font-mono">Scope 1 emissions increased by 400% while energy stayed flat.</p>
                           </div>
                        </div>
                     </div>
                  </div>
                </motion.div>
              </>
            )}
          </AnimatePresence>
        </main>
      </div>

      {/* GHG Modal Integration */}
      <AnimatePresence>
        {isGHGModalOpen && (
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-[100] flex items-center justify-center p-6">
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="bg-white rounded-3xl w-full max-w-4xl shadow-2xl flex flex-col overflow-hidden max-h-[90vh]"
            >
              <div className="p-6 border-b border-[#E5E3DC] flex items-center justify-between shrink-0 bg-white">
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 rounded-2xl bg-[#1A1A1A] flex items-center justify-center text-primary shadow-xl shadow-green-500/10">
                    <Calculator size={24} />
                  </div>
                  <div>
                    <h2 className="text-2xl font-bold tracking-tight text-[#111827]">GHG Calculator Engine</h2>
                    <p className="text-[10px] text-[#9CA3AF] uppercase tracking-widest font-bold">Standard: DEFRA 2025 • CEA India v18</p>
                  </div>
                </div>
                <button 
                  onClick={() => setIsGHGModalOpen(false)}
                  className="w-10 h-10 rounded-full hover:bg-gray-100 flex items-center justify-center transition-colors text-gray-400 hover:text-gray-900"
                >
                  <X size={20} />
                </button>
              </div>
              
              <GHGCalculator 
                formData={formData} 
                onSync={(newData) => {
                  setFormData(newData);
                  showToast("Emission metrics synced to Principle 6");
                }} 
                onClose={() => setIsGHGModalOpen(false)} 
              />
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {isReportViewOpen && (
          <div className="fixed inset-0 z-[300] overflow-y-auto">
            <ReportView 
              data={BRSR_DATA} 
              formData={formData} 
              currentFY={currentFY} 
              onClose={() => setIsReportViewOpen(false)} 
            />
          </div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {isBenchmarkingOpen && (
          <div className="fixed inset-0 z-[300] overflow-y-auto bg-white">
            <BenchmarkingView 
              formData={formData} 
              companyName={formData['A-02'] || formData['sec_a__0__A-02__Entity_Name'] || 'Kirloskar Industries'}
              onBack={() => setIsBenchmarkingOpen(false)}
            />
          </div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {isMaterialityOpen && (
          <div className="fixed inset-0 z-[300] overflow-y-auto bg-white">
            <MaterialityAssessment 
              formData={formData}
              onSync={(newData) => {
                setFormData(newData);
                showToast("Material topics synced to Section A (Disclosure 26)");
                setIsMaterialityOpen(false);
              }}
              onClose={() => setIsMaterialityOpen(false)}
            />
          </div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {isHistoryOpen && (
          <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm">
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="bg-white rounded-2xl shadow-2xl w-full max-w-lg overflow-hidden flex flex-col h-[600px]"
            >
              <div className="px-6 py-4 border-b flex items-center justify-between bg-gray-50">
                <div className="flex items-center gap-2">
                  <History size={20} className="text-blue-600" />
                  <div>
                    <h3 className="font-bold text-gray-900">Version History</h3>
                    <p className="text-[10px] text-gray-400 font-bold uppercase tracking-widest">Restore previous report states</p>
                  </div>
                </div>
                <button onClick={() => setIsHistoryOpen(false)} className="text-gray-400 hover:text-gray-600">
                  <X size={20} />
                </button>
              </div>

              <div className="flex-1 overflow-y-auto p-4 space-y-3">
                {versions.length === 0 ? (
                  <div className="h-full flex flex-col items-center justify-center text-center p-8">
                    <div className="w-16 h-16 bg-gray-50 rounded-full flex items-center justify-center text-gray-300 mb-4">
                      <Clock size={32} />
                    </div>
                    <h4 className="font-bold text-gray-400">No versions saved yet</h4>
                    <p className="text-xs text-gray-300 max-w-[200px] mt-1">Manual snapshots will appear here for audit history.</p>
                  </div>
                ) : (
                  versions.map((v) => (
                    <div key={v.id} className="group relative bg-white border border-gray-100 rounded-xl p-4 flex items-center justify-between hover:border-blue-200 hover:bg-blue-50/30 transition-all shadow-sm">
                      <div className="flex items-center gap-4">
                        <div className="w-10 h-10 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center">
                          <Clock size={20} />
                        </div>
                        <div>
                          <p className="text-sm font-bold text-gray-800">{v.label}</p>
                          <p className="text-[10px] text-gray-400 font-medium">
                            {new Date(v.timestamp).toLocaleString(undefined, { 
                              dateStyle: 'medium', 
                              timeStyle: 'short' 
                            })} • {Object.keys(v.data).length} metrics
                          </p>
                        </div>
                      </div>
                      <button 
                        onClick={() => handleRevert(v)}
                        className="px-4 py-1.5 bg-blue-600 text-white text-[10px] font-bold uppercase tracking-wider rounded-md opacity-0 group-hover:opacity-100 transition-all hover:bg-blue-700 active:scale-95"
                      >
                        Restore
                      </button>
                    </div>
                  ))
                )}
              </div>

              <div className="p-4 bg-gray-50 border-t text-center">
                <p className="text-[10px] text-gray-400 font-medium">
                  Versions are stored locally to your browser's persistent storage.
                </p>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      <div id="toast" className="fixed bottom-12 left-1/2 -translate-x-1/2 bg-[#1A1A1A] text-white px-7 py-3.5 rounded-xl shadow-2xl z-[200] opacity-0 transition-opacity duration-300 pointer-events-none text-sm font-bold flex items-center gap-4 border border-[#374151]">
        <CheckCircle2 size={20} className="text-primary" />
        <span id="toast-msg"></span>
      </div>
    </div>
  );

  function showToast(msg: string) {
    const t = document.getElementById('toast');
    const m = document.getElementById('toast-msg');
    if (t && m) {
      m.textContent = msg;
      t.style.opacity = '1';
      setTimeout(() => { t.style.opacity = '0'; }, 3000);
    }
  }
}

