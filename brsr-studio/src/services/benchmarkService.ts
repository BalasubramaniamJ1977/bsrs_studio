
export interface CompetitorData {
  id: string;
  name: string;
  isIndustryAverage?: boolean;
  metrics: {
    ghgIntensity: number; // MT/INR Crore
    employeeTurnover: number; // %
    waterIntensity: number; // KL/INR Crore
    renewableEnergy: number; // %
  };
}

export const PEER_DATA: CompetitorData[] = [
  {
    id: 'industry-avg',
    name: 'Industry Average',
    isIndustryAverage: true,
    metrics: {
      ghgIntensity: 2.8,
      employeeTurnover: 12.5,
      waterIntensity: 45.2,
      renewableEnergy: 18.5,
    }
  },
  {
    id: 'competitor-1',
    name: 'ForgeTech Solutions',
    metrics: {
      ghgIntensity: 3.1,
      employeeTurnover: 15.2,
      waterIntensity: 52.1,
      renewableEnergy: 12.0,
    }
  },
  {
    id: 'competitor-2',
    name: 'Precision Castings Ltd',
    metrics: {
      ghgIntensity: 2.4,
      employeeTurnover: 10.8,
      waterIntensity: 38.5,
      renewableEnergy: 25.0,
    }
  },
  {
    id: 'competitor-3',
    name: 'AutoParts Global',
    metrics: {
      ghgIntensity: 3.5,
      employeeTurnover: 18.0,
      waterIntensity: 65.0,
      renewableEnergy: 5.5,
    }
  }
];
