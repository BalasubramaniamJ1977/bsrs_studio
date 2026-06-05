import React, { useState, useEffect } from "react";
import {
  Target,
  ArrowRight,
  ArrowLeft,
  Grid3x3,
  CheckCircle2,
  Factory,
  ChevronDown,
  Plus,
  Trash2,
} from "lucide-react";
import { syncGHGToReport } from "../lib/state-utils";
import { BRSR_DATA } from "../constants";
import { MATERIALITY_DB } from "../data/materiality_db";

interface Topic {
  id: string;
  name: string;
  source: "SASB" | "GRI" | "Custom";
  businessImportance: number; // 0-10
  stakeholderImportance: number; // 0-10
  selected: boolean;
}

interface Props {
  formData: Record<string, string>;
  onSync: (newData: Record<string, string>) => void;
  onClose: () => void;
}

export default function MaterialityAssessment({
  formData,
  onSync,
  onClose,
}: Props) {
  const [step, setStep] = useState<1 | 2>(1);
  const [selectedSector, setSelectedSector] = useState<string>(
    MATERIALITY_DB[0].sector,
  );
  const [selectedIndustry, setSelectedIndustry] = useState<string>(
    MATERIALITY_DB[0].industries[0].id,
  );

  const [topics, setTopics] = useState<Topic[]>([]);
  const [activeTopic, setActiveTopic] = useState<string | null>(null);
  const [newTopicName, setNewTopicName] = useState("");

  // Initialize topics based on previously saved form data if applicable
  useEffect(() => {
    const complexKey = Object.keys(formData).find(k => k.includes('__A-26__'));
    const existing = complexKey ? formData[complexKey] : formData["A-26"];
    let preSelectedIds: string[] = [];
    if (existing && existing !== "na") {
      preSelectedIds = existing.split(",").map((s) => s.trim());
    }

    const sectorData =
      MATERIALITY_DB.find((s) => s.sector === selectedSector) ||
      MATERIALITY_DB[0];
    const industryData =
      sectorData.industries.find((i) => i.id === selectedIndustry) ||
      sectorData.industries[0];

    // De-duplicate topics if any overlap between SASB and GRI
    const allTopics: Topic[] = [];
    let tid = 0;

    industryData.sasbTopics.forEach((t) => {
      allTopics.push({
        id: `t_${++tid}`,
        name: t,
        source: "SASB",
        businessImportance: 8,
        stakeholderImportance: 8,
        selected: preSelectedIds.length > 0 ? preSelectedIds.includes(t) : true, // Default to true if no saved data
      });
    });

    industryData.griTopics.forEach((t) => {
      if (!allTopics.find((at) => at.name === t)) {
        allTopics.push({
          id: `t_${++tid}`,
          name: t,
          source: "GRI",
          businessImportance: 7,
          stakeholderImportance: 7,
          selected:
            preSelectedIds.length > 0 ? preSelectedIds.includes(t) : false, // Default to false to avoid overwhelming
        });
      }
    });

    // Add back any custom pre-selected topics that were saved previously
    preSelectedIds.forEach((ps) => {
      if (!allTopics.find((at) => at.name === ps)) {
        allTopics.push({
          id: `t_custom_${++tid}`,
          name: ps,
          source: "Custom",
          businessImportance: 6,
          stakeholderImportance: 6,
          selected: true,
        });
      }
    });

    setTopics(allTopics);
    setActiveTopic(null);
  }, [selectedSector, selectedIndustry]); // Note: removing formData from dependency array to avoid reset on every keystroke

  const handleSectorChange = (sectorName: string) => {
    setSelectedSector(sectorName);
    const sectorData = MATERIALITY_DB.find((s) => s.sector === sectorName);
    if (sectorData && sectorData.industries.length > 0) {
      setSelectedIndustry(sectorData.industries[0].id);
    }
  };

  const toggleTopic = (id: string) => {
    setTopics((prev) =>
      prev.map((t) => (t.id === id ? { ...t, selected: !t.selected } : t)),
    );
  };

  const handleUpdateTopic = (
    id: string,
    field: "businessImportance" | "stakeholderImportance",
    val: number,
  ) => {
    setTopics((prev) =>
      prev.map((t) => (t.id === id ? { ...t, [field]: val } : t)),
    );
  };

  const addCustomTopic = () => {
    if (!newTopicName.trim()) return;
    const newTopic: Topic = {
      id: `custom_${Date.now()}`,
      name: newTopicName.trim(),
      source: "Custom",
      businessImportance: 5,
      stakeholderImportance: 5,
      selected: true,
    };
    setTopics((prev) => [...prev, newTopic]);
    setNewTopicName("");
  };

  const selectedTopics = topics.filter((t) => t.selected);

  const handleSync = () => {
    const topicsStr = selectedTopics.map((t) => t.name).join(", ");

    let newData = { ...formData };
    newData = syncGHGToReport(
      BRSR_DATA,
      newData,
      "A-26",
      topicsStr || "None selected",
      "MATERIALITY",
    );

    onSync(newData);
  };

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <div className="bg-white border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={step === 2 ? () => setStep(1) : onClose}
              className="w-10 h-10 hover:bg-gray-100 rounded-full flex items-center justify-center transition-colors text-gray-500 hover:text-gray-900"
            >
              <ArrowLeft size={20} />
            </button>
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-indigo-50 flex items-center justify-center text-indigo-600 shadow-sm">
                <Target size={18} />
              </div>
              <div>
                <h2 className="text-sm font-bold tracking-tight text-gray-900">
                  Materiality Assessment
                </h2>
                <p className="text-[10px] text-gray-400 font-bold uppercase tracking-widest">
                  {step === 1
                    ? "Step 1: Identify Topics"
                    : "Step 2: Score & Matrix"}
                </p>
              </div>
            </div>
          </div>
          {step === 2 && (
            <button
              onClick={handleSync}
              className="bg-indigo-600 hover:bg-indigo-700 text-white px-5 py-2 rounded-lg font-bold text-sm flex items-center justify-center gap-2 transition-all shadow-md shadow-indigo-600/10 active:scale-95"
            >
              <span>Push to Report</span>
              <ArrowRight size={16} />
            </button>
          )}
        </div>
      </div>

      <div className="flex-1 max-w-7xl mx-auto w-full p-6 lg:p-8 flex flex-col lg:flex-row gap-8">
        {step === 1 && (
          <div className="w-full h-full min-h-[600px] flex flex-col bg-white rounded-2xl shadow-sm border border-gray-200">
            <div className="p-6 border-b border-gray-100 shrink-0">
              <h3 className="font-bold text-xl text-gray-900 mb-2">
                1. Select Industry & Material Topics
              </h3>
              <p className="text-sm text-gray-500">
                Choose your sector and industry to load relevant topics from
                SASB and GRI standard databases. Select all topics that are
                material to your business operations.
              </p>
            </div>

            <div className="p-6 flex-1 overflow-y-auto">
              {/* Sector / Industry Config */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8 pt-2">
                <div>
                  <label className="text-xs font-bold text-indigo-500 uppercase tracking-widest mb-2 flex items-center gap-2">
                    <Factory size={14} /> Sector
                  </label>
                  <div className="relative">
                    <select
                      className="appearance-none w-full bg-indigo-50/50 hover:bg-indigo-50 border border-indigo-100/50 text-sm font-semibold text-gray-800 px-4 py-3 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-colors cursor-pointer"
                      value={selectedSector}
                      onChange={(e) => handleSectorChange(e.target.value)}
                    >
                      {MATERIALITY_DB.map((sec) => (
                        <option key={sec.sector} value={sec.sector}>
                          {sec.sector}
                        </option>
                      ))}
                    </select>
                    <ChevronDown
                      size={16}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-indigo-500 pointer-events-none"
                    />
                  </div>
                </div>

                <div>
                  <label className="text-xs font-bold text-indigo-500 uppercase tracking-widest mb-2 flex items-center gap-2">
                    Industry Subsector
                  </label>
                  <div className="relative">
                    <select
                      className="appearance-none w-full bg-indigo-50/50 hover:bg-indigo-50 border border-indigo-100/50 text-sm font-semibold text-gray-800 px-4 py-3 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-colors cursor-pointer"
                      value={selectedIndustry}
                      onChange={(e) => setSelectedIndustry(e.target.value)}
                    >
                      {(
                        MATERIALITY_DB.find((s) => s.sector === selectedSector)
                          ?.industries || []
                      ).map((ind) => (
                        <option key={ind.id} value={ind.id}>
                          {ind.name}
                        </option>
                      ))}
                    </select>
                    <ChevronDown
                      size={16}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-indigo-500 pointer-events-none"
                    />
                  </div>
                </div>
              </div>

              {/* Topics Selection Layout */}
              <div className="flex bg-gray-50/50 rounded-xl border border-gray-200 p-1 shrink-0 mb-6 max-w-xl">
                <input
                  type="text"
                  className="flex-1 bg-transparent px-3 py-2 text-sm focus:outline-none text-gray-700 placeholder:text-gray-400 font-medium"
                  placeholder="Add custom material topic..."
                  value={newTopicName}
                  onChange={(e) => setNewTopicName(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") addCustomTopic();
                  }}
                />
                <button
                  onClick={addCustomTopic}
                  className="bg-white border border-gray-200 rounded-lg p-2 text-gray-600 hover:text-indigo-600 hover:border-indigo-200 shadow-sm transition-colors cursor-pointer"
                >
                  <Plus size={16} />
                </button>
              </div>

              <div className="space-y-3">
                {topics.map((topic) => (
                  <div
                    key={topic.id}
                    className={`flex items-center p-3 rounded-xl border transition-all cursor-pointer group ${topic.selected ? "border-indigo-500 bg-indigo-50/30" : "border-gray-200 bg-white hover:border-gray-300"}`}
                    onClick={() => toggleTopic(topic.id)}
                  >
                    <button
                      className={`w-6 h-6 rounded mr-4 flex shrink-0 items-center justify-center border transition-colors ${topic.selected ? "bg-indigo-600 border-indigo-600 text-white" : "border-gray-300 bg-white group-hover:border-indigo-300"}`}
                    >
                      {topic.selected && <CheckCircle2 size={16} />}
                    </button>
                    <div className="flex-1">
                      <p className="text-sm font-bold text-gray-800">
                        {topic.name}
                      </p>
                    </div>
                    <span
                      className={`text-[10px] uppercase font-bold tracking-wider px-2 py-1 rounded ${topic.source === "SASB" ? "bg-blue-100 text-blue-700" : topic.source === "GRI" ? "bg-emerald-100 text-emerald-700" : "bg-gray-100 text-gray-600"}`}
                    >
                      {topic.source}
                    </span>
                    {topic.source === "Custom" && (
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setTopics((prev) =>
                            prev.filter((t) => t.id !== topic.id),
                          );
                        }}
                        className="ml-3 text-gray-400 hover:text-red-500 p-1"
                      >
                        <Trash2 size={16} />
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="p-6 border-t border-gray-100 bg-gray-50 flex items-center justify-between shrink-0">
              <p className="text-sm text-gray-600 font-medium whitespace-nowrap">
                <span className="font-bold text-indigo-600 text-lg">
                  {selectedTopics.length}
                </span>{" "}
                topics selected
              </p>
              <button
                onClick={() => setStep(2)}
                disabled={selectedTopics.length === 0}
                className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 disabled:pointer-events-none text-white px-8 py-3 rounded-xl font-bold text-sm flex items-center justify-center gap-2 transition-all shadow-md active:scale-95 group"
              >
                <span>Continue to Scoring</span>
                <ArrowRight
                  size={16}
                  className="group-hover:translate-x-1 transition-transform"
                />
              </button>
            </div>
          </div>
        )}

        {step === 2 && (
          <>
            {/* Left column: Topic Scoring */}
            <div className="w-full lg:w-1/3 flex flex-col min-h-[600px] h-full bg-white rounded-2xl shadow-sm border border-gray-200">
              <div className="p-6 border-b border-gray-100 shrink-0">
                <h3 className="font-bold text-gray-900 mb-1">
                  2. Score Selected Topics
                </h3>
                <p className="text-xs text-gray-500 leading-relaxed">
                  Score each topic on its business and stakeholder impact (1-10)
                  to map your Materiality Matrix.
                </p>
              </div>

              <div className="p-4 space-y-3 overflow-y-auto flex-1 min-h-[300px]">
                {selectedTopics.length === 0 ? (
                  <div className="text-sm text-gray-500 text-center py-8">
                    No topics selected.
                  </div>
                ) : (
                  selectedTopics.map((topic) => (
                    <div
                      key={topic.id}
                      className={`p-4 rounded-xl border transition-all cursor-pointer group ${activeTopic === topic.id ? "border-indigo-500 shadow-md bg-white" : "border-gray-200 bg-gray-50/50 hover:bg-white hover:border-gray-300"}`}
                      onClick={() =>
                        setActiveTopic(
                          activeTopic === topic.id ? null : topic.id,
                        )
                      }
                    >
                      <div className="flex items-start justify-between">
                        <p className="text-sm font-bold text-gray-800 leading-snug pr-4">
                          {topic.name}
                        </p>
                        <span
                          className={`shrink-0 text-[9px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded ${topic.source === "SASB" ? "bg-blue-100 text-blue-700" : topic.source === "GRI" ? "bg-emerald-100 text-emerald-700" : "bg-gray-100 text-gray-600"}`}
                        >
                          {topic.source}
                        </span>
                      </div>

                      {activeTopic === topic.id ? (
                        <div
                          className="mt-4 pt-4 border-t border-gray-200/60 space-y-4"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <div>
                            <div className="flex justify-between mb-1">
                              <label className="text-xs font-bold text-gray-500">
                                Business Impact
                              </label>
                              <span className="text-xs font-mono text-indigo-600 bg-indigo-100 px-1.5 py-0.5 rounded">
                                {topic.businessImportance}/10
                              </span>
                            </div>
                            <input
                              type="range"
                              min="1"
                              max="10"
                              value={topic.businessImportance}
                              onChange={(e) =>
                                handleUpdateTopic(
                                  topic.id,
                                  "businessImportance",
                                  parseInt(e.target.value),
                                )
                              }
                              className="w-full accent-indigo-600"
                            />
                          </div>
                          <div>
                            <div className="flex justify-between mb-1">
                              <label className="text-xs font-bold text-gray-500">
                                Stakeholder Importance
                              </label>
                              <span className="text-xs font-mono text-indigo-600 bg-indigo-100 px-1.5 py-0.5 rounded">
                                {topic.stakeholderImportance}/10
                              </span>
                            </div>
                            <input
                              type="range"
                              min="1"
                              max="10"
                              value={topic.stakeholderImportance}
                              onChange={(e) =>
                                handleUpdateTopic(
                                  topic.id,
                                  "stakeholderImportance",
                                  parseInt(e.target.value),
                                )
                              }
                              className="w-full accent-indigo-600"
                            />
                          </div>
                        </div>
                      ) : (
                        <div className="mt-2 flex gap-4 text-[10px] font-medium text-gray-500">
                          <span className="flex items-center gap-1.5">
                            <div className="w-1.5 h-1.5 rounded-full bg-blue-400"></div>{" "}
                            Business: {topic.businessImportance}/10
                          </span>
                          <span className="flex items-center gap-1.5">
                            <div className="w-1.5 h-1.5 rounded-full bg-emerald-400"></div>{" "}
                            Stakeholder: {topic.stakeholderImportance}/10
                          </span>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Right column: Materiality Matrix */}
            <div className="w-full lg:w-2/3 min-h-[600px] flex flex-col bg-white rounded-2xl shadow-sm border border-gray-200 relative p-8">
              <div className="flex items-center gap-2 mb-8">
                <Grid3x3 size={18} className="text-indigo-600" />
                <h3 className="font-bold text-gray-900">Materiality Matrix</h3>
              </div>

              <div className="flex-1 relative aspect-square max-h-[500px] w-full max-w-[500px] mx-auto border-l-2 border-b-2 border-gray-300 mb-8 bg-white rounded-tr-lg">
                <div className="absolute -bottom-10 left-1/2 -translate-x-1/2 text-[10px] font-bold text-gray-500 uppercase tracking-widest whitespace-nowrap">
                  Importance to Business Impact →
                </div>
                <div className="absolute top-1/2 -left-12 -translate-y-1/2 -rotate-90 text-[10px] font-bold text-gray-500 uppercase tracking-widest whitespace-nowrap">
                  Importance to Stakeholders →
                </div>

                {/* Matrix quadrants */}
                <div className="absolute inset-0 grid grid-cols-2 grid-rows-2">
                  <div className="border-r border-b border-gray-200/50 bg-red-50/5"></div>
                  <div className="border-b border-gray-200/50 bg-amber-50/10"></div>
                  <div className="border-r border-gray-200/50 bg-gray-100/30"></div>
                  <div className="bg-emerald-50/10"></div>
                </div>

                {/* Plot points */}
                {selectedTopics.map((topic) => (
                  <div
                    key={topic.id}
                    className={`absolute w-3.5 h-3.5 rounded-full -ml-[7px] -mt-[7px] transition-all duration-300 group cursor-pointer border shadow-sm ${
                      topic.id === activeTopic
                        ? "bg-indigo-600 border-indigo-700 ring-4 ring-indigo-500/20 z-[70]"
                        : "bg-indigo-400 border-indigo-500 z-10 hover:bg-indigo-500"
                    }`}
                    style={{
                      left: `${(topic.businessImportance / 10) * 100}%`,
                      bottom: `${(topic.stakeholderImportance / 10) * 100}%`,
                    }}
                    onClick={() => setActiveTopic(topic.id)}
                  >
                    <div
                      className={`absolute w-max max-w-[150px] whitespace-pre-wrap text-center bg-gray-900 text-white text-[10px] py-1.5 px-2.5 rounded-md opacity-0 group-hover:opacity-100 transition-opacity -top-8 left-1/2 -translate-x-1/2 font-medium pointer-events-none shadow-xl ${topic.id === activeTopic ? "opacity-100" : ""}`}
                    >
                      {topic.name}
                      <div className="absolute -bottom-1 left-1/2 -translate-x-1/2 border-[5px] border-transparent border-t-gray-900"></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
