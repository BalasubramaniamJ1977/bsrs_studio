export type IndicatorType = 'Mandatory' | 'Essential' | 'Leadership' | 'Conditional';

export type FieldType = 'Text' | 'Number' | 'Number / Text' | 'Dropdown' | 'Date' | 'select' | 'Number / Text';

export interface BRSRField {
  id: string;
  name: string;
  label?: string; // Used in the suggested fix
  field?: string;
  type: string;
  unit: string;
  indicator: IndicatorType;
  notes?: string;
  options?: string[]; // For dropdowns
  value?: string; // Per-field value for easier state tracking if needed
  source?: string; // e.g., 'GHG_ENGINE'
  audit_ref?: string; // Traceability
}

export interface BRSRQuestion {
  question: string;
  fields: BRSRField[];
}

export interface BRSRSection {
  id: string;
  section: string;
  name: string;
  icon: string;
  total: number;
  essential: number;
  mandatory: number;
  leadership: number;
  conditional: number;
  questions: BRSRQuestion[];
}

export interface AppState {
  formData: Record<string, string>;
  currentFY: string;
  activeSection: string; // id
  isGHGModalOpen: boolean;
  // ... other UI states
}
