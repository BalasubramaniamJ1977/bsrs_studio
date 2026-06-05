import { BRSRSection } from './types';

export const BRSR_DATA: BRSRSection[] = [
  {
    id: "sec_a",
    section: "Section A",
    name: "General Disclosures",
    icon: "🏢",
    total: 58,
    essential: 58,
    mandatory: 58,
    leadership: 0,
    conditional: 0,
    questions: [
      {
        question: "Details of the listed entity",
        fields: [
          { id: "A-01", name: "Corporate Identity Number (CIN)", field: "CIN", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-02", name: "Entity Name", field: "Name", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-03", name: "Year of Incorporation", field: "Year", type: "Number", unit: "YYYY", indicator: "Mandatory" },
          { id: "A-04", name: "Registered Office Address", field: "Address", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-05", name: "Corporate Address", field: "Address", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-06", name: "Email", field: "Email", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-07", name: "Telephone", field: "Phone", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-08", name: "Website", field: "URL", type: "Text", unit: "URL", indicator: "Mandatory" },
          { id: "A-09", name: "Financial Year", field: "Year", type: "Text", unit: "YYYY-YY", indicator: "Mandatory" },
          { id: "A-10", name: "Stock Exchange(s)", field: "Listing", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-11", name: "Paid-up Capital", field: "Capital", type: "Number", unit: "INR", indicator: "Mandatory" },
          { id: "A-12a", name: "Contact Person Name", field: "Name", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-12b", name: "Contact Designation", field: "Designation", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-12c", name: "Contact Email", field: "Email", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-12d", name: "Contact Telephone", field: "Phone", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-13", name: "Reporting Boundary", field: "Scope", type: "Dropdown", unit: "Standalone/Consolidated", indicator: "Mandatory" },
          { id: "A-14", name: "Assurance Provider Name", field: "Name", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-15", name: "Type of Assurance Obtained", field: "Type", type: "Text", unit: "–", indicator: "Mandatory" }
        ]
      },
      {
        question: "Business activities and products",
        fields: [
          { id: "A-16a", name: "Main Business Activity", field: "Activity Description", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-16b", name: "Sub Business Activity", field: "Sub Activity Description", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-16c", name: "Activity Turnover %", field: "% Contribution", type: "Number", unit: "%", indicator: "Mandatory" },
          { id: "A-17a", name: "Main Product / Service", field: "Product Name", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "A-17b", name: "NIC Code (2008)", field: "NIC Code", type: "Text", unit: "Code", indicator: "Mandatory" },
          { id: "A-17c", name: "Product Turnover %", field: "% Contribution", type: "Number", unit: "%", indicator: "Mandatory" }
        ]
      },
      {
        question: "Operations and markets",
        fields: [
          { id: "A-18a", name: "National Plants", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-18b", name: "National Offices", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-18c", name: "International Plants", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-18d", name: "International Offices", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-19a", name: "National States Served", field: "States", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-19b", name: "Intl. Countries Served", field: "Countries", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-19c", name: "Export Contribution %", field: "Share", type: "Number", unit: "%", indicator: "Mandatory" },
          { id: "A-19d", name: "Customer Types Brief", field: "Description", type: "Text", unit: "–", indicator: "Mandatory" }
        ]
      },
      {
        question: "Employees and workers",
        fields: [
          { id: "A-20-01", name: "Male Perm. Employees", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-02", name: "Female Perm. Employees", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-03", name: "Total Perm. Employees", field: "Total", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-04", name: "Male Other Employees", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-05", name: "Female Other Employees", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-06", name: "Total Other Employees", field: "Total", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-07", name: "Male Perm. Workers", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-08", name: "Female Perm. Workers", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-09", name: "Total Perm. Workers", field: "Total", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-10", name: "Male Other Workers", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-11", name: "Female Other Workers", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-12", name: "Total Other Workers", field: "Total", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-13", name: "Total DA Employees", field: "Total", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-20-14", name: "Total DA Workers", field: "Total", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-21a", name: "Women on Board (%)", field: "Representation", type: "Number", unit: "%", indicator: "Mandatory" },
          { id: "A-21b", name: "Women in KMP (%)", field: "Representation", type: "Number", unit: "%", indicator: "Mandatory" },
          { id: "A-22a", name: "Employee Turnover (%)", field: "Rate", type: "Number", unit: "%", indicator: "Mandatory" },
          { id: "A-22b", name: "Worker Turnover (%)", field: "Rate", type: "Number", unit: "%", indicator: "Mandatory" }
        ]
      },
      {
        question: "Holding, Subsidiary and Associate Companies",
        fields: [
          { id: "A-23a", name: "Total Subsidiaries", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-23b", name: "Associate Companies", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" },
          { id: "A-23c", name: "Joint Ventures", field: "Count", type: "Number", unit: "Count", indicator: "Mandatory" }
        ]
      },
      {
        question: "CSR and Financials",
        fields: [
          { id: "A-24a", name: "CSR Applicable?", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "A-24b", name: "Turnover (INR)", field: "Amount", type: "Number", unit: "INR", indicator: "Mandatory" },
          { id: "A-24c", name: "Net Worth (INR)", field: "Amount", type: "Number", unit: "INR", indicator: "Mandatory" }
        ]
      },
      {
        question: "Transparency and Grievances",
        fields: [
          { id: "A-25-01", name: "Communities Mechanism", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "A-25-04", name: "Investors Mechanism", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "A-25-07", name: "Employees Mechanism", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "A-25-10", name: "Customers Mechanism", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" }
        ]
      },
      {
        question: "Material Responsible Business Conduct Issues",
        fields: [
          { id: "A-26", name: "Material Topics", field: "Topics", type: "Text", unit: "–", indicator: "Mandatory" }
        ]
      }
    ]
  },
  {
    id: "sec_b",
    section: "Section B",
    name: "Management & Process",
    icon: "⚙️",
    total: 60,
    essential: 60,
    mandatory: 60,
    leadership: 0,
    conditional: 0,
    questions: [
      {
        question: "Policy and management",
        fields: [
          { id: "B-01a-P1", name: "P1 Policy Coverage", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01a-P2", name: "P2 Policy Coverage", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01a-P3", name: "P3 Policy Coverage", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01a-P4", name: "P4 Policy Coverage", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01a-P5", name: "P5 Policy Coverage", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01a-P6", name: "P6 Policy Coverage", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01a-P7", name: "P7 Policy Coverage", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01a-P8", name: "P8 Policy Coverage", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01a-P9", name: "P9 Policy Coverage", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01b-P1", name: "P1 Board Approved", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01b-P2", name: "P2 Board Approved", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01b-P3", name: "P3 Board Approved", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01b-P4", name: "P4 Board Approved", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01b-P5", name: "P5 Board Approved", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01b-P6", name: "P6 Board Approved", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01b-P7", name: "P7 Board Approved", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01b-P8", name: "P8 Board Approved", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01b-P9", name: "P9 Board Approved", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-01c", name: "Policy Web Link", field: "URL", type: "Text", unit: "URL", indicator: "Mandatory" },
          { id: "B-02", name: "Translated to Procedures", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-02a-P1", name: "P1 Procedures Set", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-02a-P3", name: "P3 Procedures Set", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-02a-P6", name: "P6 Procedures Set", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-03", name: "Value Chain Coverage", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-04", name: "Codes & Standards Adopted", field: "Standards", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "B-05", name: "ESG Commitments & Goals", field: "Description", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "B-06", name: "Performance Monitoring", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-07", name: "Director ESG Statement", field: "Description", type: "Text", unit: "–", indicator: "Mandatory" }
        ]
      },
      {
        question: "Governance & Review",
        fields: [
          { id: "B-08", name: "Highest Authority Discl.", field: "Designation", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "B-08a", name: "ESG Lead Name", field: "Name", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "B-09a", name: "Sustainability Committee", field: "Exists?", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-09b", name: "Committee Name & Roles", field: "Description", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "B-10a", name: "Principle Review Freq", field: "Frequency", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "B-10b", name: "Compliance Review Freq", field: "Frequency", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "B-11", name: "Independent assessment", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Mandatory" },
          { id: "B-11a", name: "Assessment Agency", field: "Name", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "B-12-P1", name: "P1 Non-Compliance Reason", field: "Reason", type: "Text", unit: "–", indicator: "Mandatory" },
          { id: "B-12-P6", name: "P6 Non-Compliance Reason", field: "Reason", type: "Text", unit: "–", indicator: "Mandatory" }
        ]
      }
    ]
  },
  {
    id: "p1",
    section: "Principle 1",
    name: "Ethics & Transparency",
    icon: "⚖️",
    total: 8,
    essential: 6,
    mandatory: 0,
    leadership: 2,
    conditional: 0,
    questions: [
      {
        question: "1. Ethics & Transparency Policies",
        fields: [
          { id: "P1-E01-1", name: "Policy Adopted", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Essential" },
          { id: "P1-E01-2", name: "Awareness Programs", field: "Count", type: "Number", unit: "Count", indicator: "Essential" }
        ]
      },
      {
        question: "2. Disciplinary actions & fines",
        fields: [
          { id: "P1-E02-1", name: "Total Fines (INR)", field: "Amount", type: "Number", unit: "INR", indicator: "Essential" },
          { id: "P1-E02-2", name: "Cases Count", field: "Count", type: "Number", unit: "Count", indicator: "Essential" }
        ]
      },
      {
        question: "Awareness & Training",
        fields: [
          { id: "P1-E01b", name: "Board Coverage (%)", field: "Share", type: "Number", unit: "%", indicator: "Essential" },
          { id: "P1-E01f", name: "Employee Coverage (%)", field: "Share", type: "Number", unit: "%", indicator: "Essential" },
          { id: "P1-E01h", name: "Worker Coverage (%)", field: "Share", type: "Number", unit: "%", indicator: "Essential" }
        ]
      }
    ]
  },
  {
    id: "p2",
    section: "Principle 2",
    name: "Sustainable Goods",
    icon: "📦",
    total: 12,
    essential: 6,
    mandatory: 0,
    leadership: 6,
    conditional: 0,
    questions: [
      {
        question: "1. Ecological investments",
        fields: [
          { id: "P2-E01-1", name: "R&D Env Inv. (%)", field: "Investment", type: "Number", unit: "%", indicator: "Essential" },
          { id: "P2-E01-2", name: "Capex Env Inv. (%)", field: "Investment", type: "Number", unit: "%", indicator: "Essential" },
          { id: "P2-E02", name: "Sustainable Sourcing (%)", field: "Sourcing", type: "Number", unit: "%", indicator: "Essential" }
        ]
      },
      {
        question: "2. Life Cycle Assessment (LCA)",
        fields: [
          { id: "P2-E03", name: "LCA Conducted?", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Essential" },
          { id: "P2-E03a", name: "% Turnover Covered", field: "Share", type: "Number", unit: "%", indicator: "Essential" }
        ]
      },
      {
        question: "3. Reclaim/Recycle",
        fields: [
          { id: "P2-E04", name: "End-of-Life Reclaim", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Essential" },
          { id: "P2-E04a", name: "Recycled Inputs (%)", field: "Share", type: "Number", unit: "%", indicator: "Essential" }
        ]
      }
    ]
  },
  {
    id: "p3",
    section: "Principle 3",
    name: "Employee Well-being",
    icon: "🏥",
    total: 30,
    essential: 20,
    mandatory: 0,
    leadership: 10,
    conditional: 0,
    questions: [
      {
        question: "1. Benefits & Insurance",
        fields: [
          { id: "P3-E01a", name: "Health Insurance (%)", field: "Coverage", type: "Number", unit: "%", indicator: "Essential" },
          { id: "P3-E01b", name: "Accident Insurance (%)", field: "Coverage", type: "Number", unit: "%", indicator: "Essential" },
          { id: "P3-E01c", name: "Maternity Benefits (%)", field: "Coverage", type: "Number", unit: "%", indicator: "Essential" },
          { id: "P3-E02a", name: "Worker Health Ins. (%)", field: "Coverage", type: "Number", unit: "%", indicator: "Essential" }
        ]
      },
      {
        question: "2. Health & Safety (LTIFR)",
        fields: [
          { id: "P3-E11-1", name: "Employee LTIFR", field: "Rate", type: "Number", unit: "/M hr", indicator: "Essential" },
          { id: "P3-E11-2", name: "Fatalities Count", field: "Count", type: "Number", unit: "Count", indicator: "Essential" },
          { id: "P3-E11-4", name: "Safety Training (%)", field: "Coverage", type: "Number", unit: "%", indicator: "Essential" }
        ]
      },
      {
        question: "3. Training & Assessment",
        fields: [
          { id: "P3-E08e", name: "Skill Training (%)", field: "Cover", type: "Number", unit: "%", indicator: "Essential" },
          { id: "P3-E09c", name: "Performance Review (%)", field: "Cover", type: "Number", unit: "%", indicator: "Essential" },
          { id: "P3-E07d", name: "Union Coverage (%)", field: "Share", type: "Number", unit: "%", indicator: "Essential" }
        ]
      }
    ]
  },
  {
    id: "p6",
    section: "Principle 6",
    name: "Environment",
    icon: "🌿",
    total: 100,
    essential: 70,
    mandatory: 0,
    leadership: 30,
    conditional: 0,
    questions: [
      {
        question: "1. Energy Consumption",
        fields: [
          { id: "P6-E01c", name: "Renewable Energy (GJ)", field: "Volume", type: "Number", unit: "GJ", indicator: "Essential" },
          { id: "P6-E01i", name: "Non-Renewable Energy (GJ)", field: "Volume", type: "Number", unit: "GJ", indicator: "Essential" },
          { id: "P6-E01j", name: "Total Energy (GJ)", field: "Volume", type: "Number", unit: "GJ", indicator: "Essential" },
          { id: "P6-E01k", name: "Energy Intensity/Rev", field: "Intensity", type: "Number", unit: "GJ/INR", indicator: "Essential" }
        ]
      },
      {
        question: "2. Water & Withdrawal",
        fields: [
          { id: "P6-E03f", name: "Total Water Withdrawal", field: "Volume", type: "Number", unit: "KL", indicator: "Essential" },
          { id: "P6-E03g", name: "Water Consumption", field: "Volume", type: "Number", unit: "KL", indicator: "Essential" },
          { id: "P6-E03h", name: "Water Intensity/Rev", field: "Intensity", type: "Number", unit: "KL/INR", indicator: "Essential" },
          { id: "P6-E04b", name: "ZLD Status", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Essential" }
        ]
      },
      {
        question: "3. Emissions (Scope 1, 2, 3)",
        fields: [
          { id: "P6-E07a", name: "Scope 1 Emissions", field: "Volume", type: "Number", unit: "MT", indicator: "Essential", source: "GHG_ENGINE" },
          { id: "P6-E07b", name: "Scope 2 Emissions", field: "Volume", type: "Number", unit: "MT", indicator: "Essential", source: "GHG_ENGINE" },
          { id: "P6-E07c", name: "Total Scope 1+2", field: "Volume", type: "Number", unit: "MT", indicator: "Essential" },
          { id: "P6-E07d", name: "GHG Intensity/Rev", field: "Intensity", type: "Number", unit: "MT/INR", indicator: "Essential" }
        ]
      },
      {
        question: "4. Air Quality (Emissions)",
        fields: [
          { id: "P6-E06a", name: "NOx Emissions", field: "Level", type: "Number", unit: "mg/Nm3", indicator: "Essential" },
          { id: "P6-E06b", name: "SOx Emissions", field: "Level", type: "Number", unit: "kg/day", indicator: "Essential" },
          { id: "P6-E06c", name: "PM Emissions", field: "Level", type: "Number", unit: "mg/Nm3", indicator: "Essential" }
        ]
      },
      {
        question: "5. Waste Management",
        fields: [
          { id: "P6-E09a", name: "Plastic Waste Total", field: "Volume", type: "Number", unit: "MT", indicator: "Essential" },
          { id: "P6-E09e", name: "Hazardous Waste Total", field: "Volume", type: "Number", unit: "MT", indicator: "Essential" },
          { id: "P6-E09h", name: "Total Waste Generated", field: "Volume", type: "Number", unit: "MT", indicator: "Essential" },
          { id: "P6-E09i", name: "Total Waste Recycled", field: "Volume", type: "Number", unit: "MT", indicator: "Essential" }
        ]
      }
    ]
  },
  {
    id: "p4",
    section: "Principle 4",
    name: "Stakeholder Engagement",
    icon: "🤝",
    total: 8,
    essential: 4,
    mandatory: 0,
    leadership: 4,
    conditional: 0,
    questions: [
      {
        question: "Process for identifying key stakeholders",
        fields: [
          { id: "P4-E01", name: "Stakeholder Identification Process", field: "Description", type: "Text", unit: "–", indicator: "Essential" }
        ]
      }
    ]
  },
  {
    id: "p5",
    section: "Principle 5",
    name: "Human Rights",
    icon: "🛡️",
    total: 10,
    essential: 6,
    mandatory: 0,
    leadership: 4,
    conditional: 0,
    questions: [
      {
        question: "1. Training and grievance redressal",
        fields: [
          { id: "P5-E01", name: "Human Rights Training (%)", field: "Coverage", type: "Number", unit: "%", indicator: "Essential" },
          { id: "P5-E04", name: "Minimum Wages Paid (%)", field: "Coverage", type: "Number", unit: "%", indicator: "Essential" }
        ]
      },
      {
        question: "2. Remuneration Breakdown (Median)",
        fields: [
          { id: "P5-E03b", name: "Median Remun. (BoD)", field: "Amount", type: "Number", unit: "INR M", indicator: "Essential" },
          { id: "P5-E03f", name: "Median Remun. (KMP)", field: "Amount", type: "Number", unit: "INR M", indicator: "Essential" },
          { id: "P5-E03h", name: "Median Remun. (Emp)", field: "Amount", type: "Number", unit: "INR M", indicator: "Essential" }
        ]
      }
    ]
  },
  {
    id: "p7",
    section: "Principle 7",
    name: "Responsible Advocacy",
    icon: "📣",
    total: 6,
    essential: 3,
    mandatory: 0,
    leadership: 3,
    conditional: 0,
    questions: [
      {
        question: "Affiliations with associations",
        fields: [
          { id: "P7-E01", name: "Trade Association Count", field: "Count", type: "Number", unit: "Count", indicator: "Essential" }
        ]
      }
    ]
  },
  {
    id: "p8",
    section: "Principle 8",
    name: "Inclusive Growth",
    icon: "🌍",
    total: 12,
    essential: 8,
    mandatory: 0,
    leadership: 4,
    conditional: 0,
    questions: [
      {
        question: "SIA and CSR projects",
        fields: [
          { id: "P8-E01", name: "Social Impact Assessments", field: "Count", type: "Number", unit: "Count", indicator: "Essential" },
          { id: "P8-E02", name: "Beneficiaries from CSR", field: "Count", type: "Number", unit: "Count", indicator: "Essential" }
        ]
      }
    ]
  },
  {
    id: "p9",
    section: "Principle 9",
    name: "Consumer Value",
    icon: "⭐",
    total: 10,
    essential: 8,
    mandatory: 0,
    leadership: 2,
    conditional: 0,
    questions: [
      {
        question: "1. Customer Complaints",
        fields: [
          { id: "P9-E01-1", name: "Grievance Mechanism", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Essential" },
          { id: "P9-E02-1", name: "Consumer Complaints", field: "Count", type: "Number", unit: "Count", indicator: "Essential" },
          { id: "P9-E03-1", name: "Data Privacy Complaints", field: "Count", type: "Number", unit: "Count", indicator: "Essential" }
        ]
      },
      {
        question: "2. Product Labelling",
        fields: [
          { id: "P9-E04-1", name: "Product Information Discl.", field: "Yes/No", type: "Dropdown", unit: "Yes/No", indicator: "Essential" },
          { id: "P9-E04-2", name: "Product Recalls", field: "Count", type: "Number", unit: "Count", indicator: "Essential" }
        ]
      }
    ]
  }
];

export const BENCHMARKS = {
  'P3-E11-1': { sector: 0.78, topQ: 0.32, unit: '/M hr', label: 'LTIFR', lowerBetter: true },
  'A-19c': { sector: 18.4, topQ: 30.0, unit: '%', label: 'Women on Board', lowerBetter: false },
  'A-19f': { sector: 5.2, topQ: 12.0, unit: '%', label: 'Women in KMP', lowerBetter: false },
  'A-20-03': { sector: 12.0, topQ: 8.0, unit: '%', label: 'Turnover Rate', lowerBetter: true },
  'P6-E07d': { sector: 1.24e-4, topQ: 7.8e-5, unit: 'MT/INR', label: 'GHG Intensity', lowerBetter: true },
  'P6-E03h': { sector: 8.1e-3, topQ: 4.0e-3, unit: 'KL/INR', label: 'Water Intensity', lowerBetter: true },
  'P2-E02': { sector: 32.0, topQ: 48.0, unit: '%', label: 'Sustainable Sourcing', lowerBetter: false },
};
