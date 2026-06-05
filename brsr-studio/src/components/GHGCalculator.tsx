import React, { useState, useMemo } from 'react';
import { Calculator, Zap, Flame, Snowflake, ArrowRight, Truck, Factory, Wind, Plus, Trash2 } from 'lucide-react';
import { syncGHGToReport } from '../lib/state-utils';
import { BRSR_DATA } from '../constants';

interface EmissionItem {
  id: string;
  typeId: string;
  consumption: number;
}

interface Factor {
  name: string;
  unit: string;
  ghg: number; // MT per unit
  energy: number; // GJ per unit
}

const STATIONARY_FACTORS: Record<string, Factor> = {
  'diesel': { name: 'Diesel (HSD)', unit: 'Litres', ghg: 0.00268, energy: 0.0360 },
  'ng': { name: 'Natural Gas', unit: 'm³', ghg: 0.00202, energy: 0.0380 },
  'lpg': { name: 'LPG', unit: 'Litres', ghg: 0.00156, energy: 0.0255 },
  'coal': { name: 'Coal (Average)', unit: 'kg', ghg: 0.00242, energy: 0.0245 },
  'fuel_oil': { name: 'Fuel Oil', unit: 'Litres', ghg: 0.00297, energy: 0.0400 },
  'kerosene': { name: 'Kerosene', unit: 'Litres', ghg: 0.00253, energy: 0.0345 },
};

const MOBILE_FACTORS: Record<string, Factor> = {
  'petrol': { name: 'Petrol (Fleet)', unit: 'Litres', ghg: 0.00231, energy: 0.0342 },
  'diesel': { name: 'Diesel (Fleet)', unit: 'Litres', ghg: 0.00268, energy: 0.0360 },
  'cng': { name: 'CNG', unit: 'kg', ghg: 0.00115, energy: 0.0440 },
  'lpg_mobile': { name: 'LPG (Auto)', unit: 'Litres', ghg: 0.00156, energy: 0.0255 },
  'electric': { name: 'Electric (EV)', unit: 'kWh', ghg: 0.000716, energy: 0.0036 },
};

const FUGITIVE_FACTORS: Record<string, Factor> = {
  'r22': { name: 'R-22', unit: 'kg', ghg: 1.810, energy: 0 },
  'r134a': { name: 'R-134a', unit: 'kg', ghg: 1.430, energy: 0 },
  'r410a': { name: 'R-410a', unit: 'kg', ghg: 2.088, energy: 0 },
  'r404a': { name: 'R-404a', unit: 'kg', ghg: 3.922, energy: 0 },
  'r407c': { name: 'R-407c', unit: 'kg', ghg: 1.774, energy: 0 },
  'r32': { name: 'R-32', unit: 'kg', ghg: 0.675, energy: 0 },
};

interface ItemRowProps {
  item: EmissionItem;
  factors: Record<string, Factor>;
  category: 'stat' | 'mob' | 'fug';
  onUpdate: (category: 'stat' | 'mob' | 'fug', id: string, val: string) => void;
  onRemove: (category: 'stat' | 'mob' | 'fug', id: string) => void;
}

const ItemRow: React.FC<ItemRowProps> = ({ 
  item, 
  factors, 
  category, 
  onUpdate, 
  onRemove 
}) => {
  const factor = factors[item.typeId];
  if (!factor) return null;
  return (
    <div className="flex items-center gap-4 bg-white border border-gray-100 p-4 rounded-xl shadow-sm animate-in slide-in-from-left-2 duration-200">
      <div className="flex-1">
        <p className="text-xs font-bold text-gray-900">{factor.name}</p>
        <p className="text-[10px] text-gray-400 font-medium">Emission factor: {factor.ghg} MT/{factor.unit}</p>
      </div>
      <div className="flex items-center gap-3">
        <input 
          type="number"
          className="w-24 bg-gray-50 border border-gray-200 rounded-lg px-3 py-2 text-sm text-right font-mono focus:border-primary focus:ring-2 focus:ring-primary/10 outline-none transition-all"
          value={item.consumption || ''}
          placeholder="0.00"
          onChange={e => onUpdate(category, item.id, e.target.value)}
        />
        <span className="text-[10px] font-bold text-gray-400 w-10 uppercase">{factor.unit}</span>
        <button 
          onClick={() => onRemove(category, item.id)}
          className="text-gray-300 hover:text-red-500 transition-colors p-1"
        >
          <Trash2 size={14} />
        </button>
      </div>
    </div>
  );
};

const AddSelector = ({ factors, onAdd }: { factors: Record<string, Factor>, onAdd: (id: string) => void }) => (
  <div className="relative group">
    <select 
      className="appearance-none bg-gray-50 border border-dashed border-gray-300 text-gray-500 text-[10px] font-bold uppercase tracking-widest px-4 py-3 rounded-xl w-full hover:border-primary hover:text-primary transition-all cursor-pointer focus:outline-none"
      onChange={e => {
        if (e.target.value) {
          onAdd(e.target.value);
          e.target.value = "";
        }
      }}
      value=""
    >
      <option value="">+ Add Source</option>
      {Object.entries(factors).map(([id, f]) => (
        <option key={id} value={id}>{f.name}</option>
      ))}
    </select>
  </div>
);

interface Props {
  formData: Record<string, string>;
  onSync: (newData: Record<string, string>) => void;
  onClose: () => void;
}

export default function GHGCalculator({ formData, onSync, onClose }: Props) {
  const [stationaryItems, setStationaryItems] = useState<EmissionItem[]>([]);
  const [mobileItems, setMobileItems] = useState<EmissionItem[]>([]);
  const [fugitiveItems, setFugitiveItems] = useState<EmissionItem[]>([]);
  const [electricity, setElectricity] = useState<number>(0);

  const results = useMemo(() => {
    const calc = (items: EmissionItem[], factorMap: Record<string, Factor>) => {
      let ghg = 0;
      let energy = 0;
      items.forEach(item => {
        const factor = factorMap[item.typeId];
        if (factor) {
          ghg += item.consumption * factor.ghg;
          energy += item.consumption * factor.energy;
        }
      });
      return { ghg, energy };
    };

    const stat = calc(stationaryItems, STATIONARY_FACTORS);
    const mob = calc(mobileItems, MOBILE_FACTORS);
    const fug = calc(fugitiveItems, FUGITIVE_FACTORS);
    const s2ghg = electricity * 0.000716; // MT per kWh
    const s2energy = electricity * 0.0036; // GJ per kWh

    return {
      s1: stat.ghg + mob.ghg + fug.ghg,
      s2: s2ghg,
      total: stat.ghg + mob.ghg + fug.ghg + s2ghg,
      energy: stat.energy + mob.energy + s2energy,
      breakdown: {
        stationary: stat.ghg,
        mobile: mob.ghg,
        fugitive: fug.ghg
      }
    };
  }, [stationaryItems, mobileItems, fugitiveItems, electricity]);

  const addItem = (category: 'stat' | 'mob' | 'fug', typeId: string) => {
    const newItem = { id: `item-${Date.now()}-${Math.random()}`, typeId, consumption: 0 };
    if (category === 'stat') setStationaryItems([...stationaryItems, newItem]);
    if (category === 'mob') setMobileItems([...mobileItems, newItem]);
    if (category === 'fug') setFugitiveItems([...fugitiveItems, newItem]);
  };

  const updateItem = (category: 'stat' | 'mob' | 'fug', id: string, consumption: string) => {
    const val = parseFloat(consumption) || 0;
    const mapper = (items: EmissionItem[]) => items.map(i => i.id === id ? { ...i, consumption: val } : i);
    if (category === 'stat') setStationaryItems(mapper(stationaryItems));
    if (category === 'mob') setMobileItems(mapper(mobileItems));
    if (category === 'fug') setFugitiveItems(mapper(fugitiveItems));
  };

  const removeItem = (category: 'stat' | 'mob' | 'fug', id: string) => {
    if (category === 'stat') setStationaryItems(stationaryItems.filter(i => i.id !== id));
    if (category === 'mob') setMobileItems(mobileItems.filter(i => i.id !== id));
    if (category === 'fug') setFugitiveItems(fugitiveItems.filter(i => i.id !== id));
  };

  const handleSync = () => {
    let newData = { ...formData };
    newData = syncGHGToReport(BRSR_DATA, newData, "P6-E07a", results.s1, "GHG-SCOPE-1");
    newData = syncGHGToReport(BRSR_DATA, newData, "P6-E07b", results.s2, "GHG-SCOPE-2");
    newData = syncGHGToReport(BRSR_DATA, newData, "P6-E07c", results.total, "GHG-TOTAL");
    newData = syncGHGToReport(BRSR_DATA, newData, "P6-E01j", results.energy, "ENERGY-TOTAL");
    onSync(newData);
    onClose();
  };

  return (
    <div className="flex flex-col h-full overflow-hidden bg-white">
      <div className="flex-1 overflow-y-auto px-8 py-10 space-y-12">
        {/* Stationary Section */}
        <section className="space-y-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
                <Factory size={18} />
              </div>
              <div>
                <h3 className="font-bold text-gray-900">Stationary Combustion</h3>
                <p className="text-[10px] text-gray-400 font-bold uppercase tracking-widest">Scope 1 Direct Emissions</p>
              </div>
            </div>
          </div>
          
          <div className="space-y-3">
            {stationaryItems.map(item => (
              <ItemRow key={item.id} item={item} factors={STATIONARY_FACTORS} category="stat" onUpdate={updateItem} onRemove={removeItem} />
            ))}
            <AddSelector factors={STATIONARY_FACTORS} onAdd={id => addItem('stat', id)} />
          </div>
        </section>

        {/* Mobile Section */}
        <section className="space-y-6">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center">
              <Truck size={18} />
            </div>
            <div>
              <h3 className="font-bold text-gray-900">Mobile Combustion</h3>
              <p className="text-[10px] text-gray-400 font-bold uppercase tracking-widest">Scope 1: Fleet & On-road</p>
            </div>
          </div>
          
          <div className="space-y-3">
            {mobileItems.map(item => (
              <ItemRow key={item.id} item={item} factors={MOBILE_FACTORS} category="mob" onUpdate={updateItem} onRemove={removeItem} />
            ))}
            <AddSelector factors={MOBILE_FACTORS} onAdd={id => addItem('mob', id)} />
          </div>
        </section>

        {/* Fugitive Section */}
        <section className="space-y-6">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-orange-50 text-orange-600 flex items-center justify-center">
              <Wind size={18} />
            </div>
            <div>
              <h3 className="font-bold text-gray-900">Fugitive Emissions</h3>
              <p className="text-[10px] text-gray-400 font-bold uppercase tracking-widest">Scope 1: Refrigerant Leakage</p>
            </div>
          </div>
          
          <div className="space-y-3">
            {fugitiveItems.map(item => (
              <ItemRow key={item.id} item={item} factors={FUGITIVE_FACTORS} category="fug" onUpdate={updateItem} onRemove={removeItem} />
            ))}
            <AddSelector factors={FUGITIVE_FACTORS} onAdd={id => addItem('fug', id)} />
          </div>
        </section>

        {/* Scope 2 Section */}
        <section className="space-y-6">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center">
              <Zap size={18} />
            </div>
            <div>
              <h3 className="font-bold text-gray-900">Purchased Electricity</h3>
              <p className="text-[10px] text-gray-400 font-bold uppercase tracking-widest">Scope 2: Location-based Grid</p>
            </div>
          </div>

          <div className="bg-gray-50 p-6 rounded-2xl border border-gray-100 flex items-center justify-between gap-8">
            <div className="flex-1">
              <p className="text-sm font-bold text-gray-700">Total Grid Consumption</p>
              <p className="text-xs text-gray-400 mt-1">Emission Factor: 0.000716 MT CO2e/kWh</p>
            </div>
            <div className="flex items-center gap-4">
              <input 
                type="number" 
                className="w-40 bg-white border border-gray-200 rounded-xl px-4 py-3 text-sm font-bold text-right text-primary focus:border-primary outline-none shadow-sm"
                value={electricity || ''}
                placeholder="0.00"
                onChange={e => setElectricity(parseFloat(e.target.value) || 0)}
              />
              <span className="text-[10px] font-bold text-gray-400 w-10 uppercase tracking-widest">kWh</span>
            </div>
          </div>
        </section>
      </div>

      {/* Results Bar */}
      <div className="bg-[#111827] p-8 shrink-0">
        <div className="max-w-4xl mx-auto flex flex-col lg:flex-row items-center justify-between gap-8">
          <div className="flex items-center gap-12">
            <div>
              <p className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-1.5">Scope 1 (Direct)</p>
              <p className="text-2xl font-mono text-emerald-400 font-bold">
                {results.s1.toFixed(3)} <span className="text-xs opacity-50 font-sans tracking-normal">MT</span>
              </p>
            </div>
            <div className="h-10 w-px bg-gray-800 hidden md:block opacity-30"></div>
            <div>
              <p className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-1.5">Scope 2 (Indirect)</p>
              <p className="text-2xl font-mono text-amber-400 font-bold">
                {results.s2.toFixed(3)} <span className="text-xs opacity-50 font-sans tracking-normal">MT</span>
              </p>
            </div>
            <div className="h-10 w-px bg-gray-800 hidden md:block opacity-30"></div>
            <div>
              <p className="text-[10px] font-bold text-gray-500 uppercase tracking-widest mb-1.5">Total Energy</p>
              <p className="text-2xl font-mono text-blue-400 font-bold">
                {results.energy.toFixed(1)} <span className="text-xs opacity-50 font-sans tracking-normal">GJ</span>
              </p>
            </div>
          </div>

          <button 
            onClick={handleSync}
            disabled={results.total === 0}
            className="w-full lg:w-auto bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 disabled:cursor-not-allowed text-white px-10 py-3.5 rounded-xl font-bold text-sm flex items-center justify-center gap-2 transition-all shadow-xl shadow-emerald-900/20 active:scale-95 group"
          >
            <span>Update BRSR Report</span>
            <ArrowRight size={16} className="transition-transform group-hover:translate-x-1" />
          </button>
        </div>
      </div>
    </div>
  );
}
