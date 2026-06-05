import React, { useMemo, useState } from 'react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer, 
  Legend, 
  Cell 
} from 'recharts';
import { PEER_DATA, CompetitorData } from '../services/benchmarkService';
import { ArrowLeft, TrendingDown, TrendingUp, Info, Plus, X as CloseIcon } from 'lucide-react';

interface Props {
  formData: Record<string, string>;
  companyName: string;
  onBack: () => void;
}

export default function BenchmarkingView({ formData, companyName, onBack }: Props) {
  const [peers, setPeers] = useState<CompetitorData[]>(PEER_DATA);
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [newPeer, setNewPeer] = useState({
    name: '',
    ghgIntensity: '',
    employeeTurnover: '',
    waterIntensity: '',
    renewableEnergy: ''
  });

  // Extract current company metrics
  const currentMetrics = useMemo(() => {
    const getVal = (id: string, defaultVal: number = 0) => {
      const entry = Object.entries(formData).find(([k]) => k.includes(`__${id}__`));
      if (!entry) return defaultVal;
      const val = parseFloat(entry[1].replace(/,/g, ''));
      return isNaN(val) ? defaultVal : val;
    };

    return {
      ghgIntensity: getVal('P6-E07d', 2.1), // Mocking if not filled for better demo
      employeeTurnover: getVal('A-20-03', 6.4),
      waterIntensity: getVal('P6-E03h', 35.5),
      renewableEnergy: 35, // Derived or estimated for now
    };
  }, [formData]);

  const chartsData = useMemo(() => {
    const common = [
      {
        id: 'current',
        name: companyName || 'My Company',
        ...currentMetrics,
        isCurrent: true
      },
      ...peers
    ];

    return {
      ghg: common.map(p => ({
        name: p.name,
        value: p.id === 'current' ? p.ghgIntensity : (p as any).metrics.ghgIntensity,
        isCurrent: p.id === 'current'
      })),
      turnover: common.map(p => ({
        name: p.name,
        value: p.id === 'current' ? p.employeeTurnover : (p as any).metrics.employeeTurnover,
        isCurrent: p.id === 'current'
      }))
    };
  }, [currentMetrics, companyName, peers]);

  const industryAvg = peers.find(p => p.isIndustryAverage);

  const handleAddPeer = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newPeer.name) return;

    const peerToAdd: CompetitorData = {
      id: `peer-${Date.now()}`,
      name: newPeer.name,
      metrics: {
        ghgIntensity: parseFloat(newPeer.ghgIntensity) || 0,
        employeeTurnover: parseFloat(newPeer.employeeTurnover) || 0,
        waterIntensity: parseFloat(newPeer.waterIntensity) || 0,
        renewableEnergy: parseFloat(newPeer.renewableEnergy) || 0
      }
    };

    setPeers([...peers, peerToAdd]);
    setIsAddModalOpen(false);
    setNewPeer({
      name: '',
      ghgIntensity: '',
      employeeTurnover: '',
      waterIntensity: '',
      renewableEnergy: ''
    });
  };

  return (
    <div className="bg-white min-h-screen p-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div className="max-w-6xl mx-auto">
        <div className="flex justify-between items-start mb-8">
          <button 
            onClick={onBack}
            className="flex items-center gap-2 text-gray-500 hover:text-primary transition-colors group"
          >
            <ArrowLeft size={16} className="group-hover:-translate-x-1 transition-transform" />
            <span className="text-sm font-bold uppercase tracking-widest">Back to Dashboard</span>
          </button>
          
          <button 
            onClick={() => setIsAddModalOpen(true)}
            className="bg-primary text-white px-6 py-2 rounded-xl text-xs font-bold shadow-lg shadow-primary/20 hover:bg-blue-700 transition-all flex items-center gap-2"
          >
            <Plus size={16} /> Add Peer Company
          </button>
        </div>

        <div className="mb-12">
          <h1 className="text-4xl font-bold text-[#111827] mb-2 tracking-tight">Peer Benchmarking</h1>
          <p className="text-gray-500">Compare your ESG performance against industry standards and major competitors.</p>
        </div>

        {/* Add Peer Modal */}
        {isAddModalOpen && (
          <div className="fixed inset-0 z-[500] flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
            <div className="bg-white rounded-3xl p-8 max-w-md w-full shadow-2xl animate-in zoom-in-95 duration-200">
              <div className="flex justify-between items-center mb-6">
                <h3 className="text-xl font-bold text-gray-900 pr-4">Add Competitor Data</h3>
                <button 
                  onClick={() => setIsAddModalOpen(false)}
                  className="text-gray-400 hover:text-gray-600 transition-colors"
                >
                  <CloseIcon size={20} />
                </button>
              </div>
              
              <form onSubmit={handleAddPeer} className="space-y-4">
                <div>
                  <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-1">Company Name</label>
                  <input 
                    type="text" 
                    required
                    value={newPeer.name}
                    onChange={e => setNewPeer({...newPeer, name: e.target.value})}
                    placeholder="e.g. Acme Industries"
                    className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-1">GHG Int. (MT/Cr)</label>
                    <input 
                      type="number" step="0.01"
                      value={newPeer.ghgIntensity}
                      onChange={e => setNewPeer({...newPeer, ghgIntensity: e.target.value})}
                      className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                    />
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-1">Turnover (%)</label>
                    <input 
                      type="number" step="0.1"
                      value={newPeer.employeeTurnover}
                      onChange={e => setNewPeer({...newPeer, employeeTurnover: e.target.value})}
                      className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all"
                    />
                  </div>
                </div>
                <button 
                  type="submit"
                  className="w-full bg-primary text-white py-3 rounded-xl font-bold text-sm shadow-lg shadow-primary/20 hover:bg-blue-700 transition-all mt-4"
                >
                  Save Competitor
                </button>
              </form>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-12">
          {/* GHG Intensity Chart */}
          <div className="bg-white border-2 border-gray-100 rounded-3xl p-8 shadow-sm">
            <div className="flex justify-between items-start mb-8">
              <div>
                <h3 className="font-bold text-gray-900 text-lg">GHG Intensity</h3>
                <p className="text-xs text-gray-400 font-bold uppercase tracking-widest">MT CO2e / INR Crore Revenue</p>
              </div>
              {currentMetrics.ghgIntensity < (industryAvg?.metrics.ghgIntensity || 0) ? (
                <div className="flex items-center gap-1 text-emerald-600 bg-emerald-50 px-3 py-1 rounded-full text-[10px] font-bold">
                  <TrendingDown size={12} /> TOP QUARTILE
                </div>
              ) : (
                <div className="flex items-center gap-1 text-amber-600 bg-amber-50 px-3 py-1 rounded-full text-[10px] font-bold">
                  <TrendingUp size={12} /> ABOVE AVERAGE
                </div>
              )}
            </div>
            
            <div className="h-64 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartsData.ghg} layout="vertical" margin={{ left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#E5E7EB" />
                  <XAxis type="number" hide />
                  <YAxis 
                    dataKey="name" 
                    type="category" 
                    width={100} 
                    axisLine={false} 
                    tickLine={false} 
                    tick={{ fontSize: 10, fontWeight: 700, fill: '#6B7280' }} 
                  />
                  <Tooltip 
                    cursor={{ fill: '#F9FAFB' }}
                    content={({ active, payload }) => {
                      if (active && payload && payload.length) {
                        return (
                          <div className="bg-gray-900 text-white p-3 rounded-lg shadow-xl text-xs border border-gray-800">
                            <p className="font-bold mb-1 opacity-60 uppercase tracking-tighter">{payload[0].payload.name}</p>
                            <p className="text-lg font-bold">{payload[0].value} <span className="text-[10px] opacity-60">MT/Cr</span></p>
                          </div>
                        );
                      }
                      return null;
                    }}
                  />
                  <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={24}>
                    {chartsData.ghg.map((entry, index) => (
                      <Cell key={index} fill={entry.isCurrent ? '#2563EB' : '#94A3B8'} fillOpacity={entry.isCurrent ? 1 : 0.3} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Employee Turnover Chart */}
          <div className="bg-white border-2 border-gray-100 rounded-3xl p-8 shadow-sm">
            <div className="flex justify-between items-start mb-8">
              <div>
                <h3 className="font-bold text-gray-900 text-lg">Employee Turnover</h3>
                <p className="text-xs text-gray-400 font-bold uppercase tracking-widest">Annual Percentage (%)</p>
              </div>
              <div className="flex items-center gap-1 text-emerald-600 bg-emerald-50 px-3 py-1 rounded-full text-[10px] font-bold">
                 <Info size={12} /> {currentMetrics.employeeTurnover < 10 ? 'HIGH RETENTION' : 'HEALTHY'}
              </div>
            </div>
            
            <div className="h-64 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartsData.turnover} layout="vertical" margin={{ left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#E5E7EB" />
                  <XAxis type="number" hide />
                  <YAxis 
                    dataKey="name" 
                    type="category" 
                    width={100} 
                    axisLine={false} 
                    tickLine={false} 
                    tick={{ fontSize: 10, fontWeight: 700, fill: '#6B7280' }} 
                  />
                  <Tooltip 
                    cursor={{ fill: '#F9FAFB' }}
                    content={({ active, payload }) => {
                      if (active && payload && payload.length) {
                        return (
                          <div className="bg-gray-900 text-white p-3 rounded-lg shadow-xl text-xs border border-gray-800">
                            <p className="font-bold mb-1 opacity-60 uppercase tracking-tighter">{payload[0].payload.name}</p>
                            <p className="text-lg font-bold">{payload[0].value}%</p>
                          </div>
                        );
                      }
                      return null;
                    }}
                  />
                  <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={24}>
                    {chartsData.turnover.map((entry, index) => (
                      <Cell key={index} fill={entry.isCurrent ? '#EA580C' : '#94A3B8'} fillOpacity={entry.isCurrent ? 1 : 0.3} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="bg-blue-50 border border-blue-100 rounded-3xl p-10">
          <div className="flex gap-6 items-start">
            <div className="w-12 h-12 bg-white rounded-2xl border border-blue-200 flex items-center justify-center text-primary shadow-sm">
              <Info size={24} />
            </div>
            <div>
              <h4 className="font-bold text-gray-900 mb-2">Benchmark Analysis</h4>
              <p className="text-sm text-gray-600 leading-relaxed mb-6">
                Your performance in <strong>GHG Intensity</strong> is currently better than the industry average by {(((industryAvg?.metrics.ghgIntensity || 0) - currentMetrics.ghgIntensity) / (industryAvg?.metrics.ghgIntensity || 1) * 100).toFixed(1)}%. 
                However, <strong>Renewable Energy</strong> adoption (35%) shows significant leadership compared to the peer average of {industryAvg?.metrics.renewableEnergy || 18.5}%.
              </p>
              <div className="flex gap-4">
                <button className="bg-primary text-white px-6 py-2 rounded-xl text-xs font-bold shadow-lg shadow-primary/20 hover:bg-blue-700 transition-colors">
                  Generate Peer Comparison PDF
                </button>
                <button className="bg-white border px-6 py-2 rounded-xl text-xs font-bold text-gray-600 hover:bg-gray-50 transition-colors">
                  View Detailed Peer Data
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
