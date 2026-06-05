import React from "react";
import { BRSRSection } from "../types";
import { Mail, Phone, Globe, Calendar, MapPin } from "lucide-react";

interface Props {
  data: BRSRSection[];
  formData: Record<string, string>;
  currentFY: string;
  onClose: () => void;
}

export default function ReportView({
  data,
  formData,
  currentFY,
  onClose,
}: Props) {
  const today = new Date().toLocaleDateString("en-IN");

  const getVal = (id: string) => {
    if (formData[id]) return formData[id];
    const complexKey = Object.keys(formData).find((k) =>
      k.includes(`__${id}__`),
    );
    return complexKey ? formData[complexKey] : formData[id] || "";
  };

  return (
    <div className="bg-white min-h-screen text-[#1a1a1a]">
      {/* Controls - Hidden from print */}
      <div className="fixed top-4 right-4 flex gap-3 print:hidden z-50">
        <button
          onClick={() => window.print()}
          className="bg-primary text-white px-6 py-2 rounded-lg font-bold shadow-lg hover:brightness-110 transition-all"
        >
          Print to PDF
        </button>
        <button
          onClick={onClose}
          className="bg-gray-100 text-gray-600 px-6 py-2 rounded-lg font-bold hover:bg-gray-200 transition-all"
        >
          Close View
        </button>
      </div>

      <div className="max-w-[1000px] mx-auto bg-white">
        {/* PAGE 1: COVER */}
        <section className="h-[1200px] bg-[#1a4480] text-white p-20 flex flex-col justify-center relative overflow-hidden page-break-after-always">
          <div className="absolute top-20 left-20 opacity-60 text-sm tracking-[0.2em] font-bold uppercase">
            Annexure I · SEBI BRSR Format
          </div>
          <h1 className="text-7xl font-bold leading-tight mb-8">
            Business Responsibility &<br />
            Sustainability Report
          </h1>
          <div className="text-3xl font-light opacity-80 mb-20 flex items-center gap-4">
            <span>FY {currentFY}</span>
            <span className="opacity-40">|</span>
            <span>{getVal("A-02") || "Entity Name"}</span>
          </div>

          <div className="mt-auto">
            <p className="text-xs uppercase tracking-widest opacity-60 font-bold mb-2">
              Report Generated
            </p>
            <p className="text-xl font-bold">{today}</p>
          </div>

          {/* Decorative element */}
          <div className="absolute -bottom-20 -right-20 w-96 h-96 bg-white/5 rounded-full blur-3xl"></div>
        </section>

        {/* PAGE 2: GENERAL DISCLOSURES */}
        <section className="p-16 min-h-[1200px] page-break-after-always">
          <header className="mb-12 border-b-2 border-gray-100 pb-8">
            <p className="text-primary font-bold uppercase tracking-widest text-sm mb-2">
              Section A
            </p>
            <h2 className="text-4xl font-bold text-gray-900">
              General Disclosures
            </h2>
            <p className="text-gray-500 mt-2">
              Corporate profile, operations, employees, subsidiaries, CSR and
              transparency disclosures.
            </p>
          </header>

          <div className="space-y-12">
            <div>
              <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 mb-6 border-l-4 border-primary pl-4">
                I. Details of the Listed Entity
              </h3>
              <div className="grid grid-cols-1 divide-y divide-gray-100 border rounded-xl overflow-hidden">
                {[
                  ["1. Corporate Identity Number (CIN)", getVal("A-01")],
                  ["2. Name of the Listed Entity", getVal("A-02")],
                  ["3. Year of Incorporation", getVal("A-03")],
                  ["4. Registered Office Address", getVal("A-04")],
                  ["5. Corporate Office Address", getVal("A-05")],
                  ["6. E-mail", getVal("A-06")],
                  ["7. Telephone", getVal("A-07")],
                  ["8. Website URL", getVal("A-08")],
                  ["9. Financial Year for Reporting", currentFY],
                  ["10. Stock Exchange Listing(s)", getVal("A-10")],
                  ["11. Paid-up Capital", `INR ${getVal("A-11")}`],
                  [
                    "12. Contact Person Details",
                    `${getVal("A-12a")} (${getVal("A-12c")})`,
                  ],
                  ["13. Reporting Boundary", getVal("A-13")],
                  ["14. Name of Assurance Provider", getVal("A-14")],
                  ["15. Type of Assurance Obtained", getVal("A-15")],
                ].map(([label, value]) => (
                  <div
                    key={label as string}
                    className="grid grid-cols-5 p-4 text-sm even:bg-gray-50/30"
                  >
                    <span className="col-span-2 font-semibold text-gray-600">
                      {label}
                    </span>
                    <span className="col-span-3 text-gray-900 font-medium">
                      {value || "Not Disclosed"}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 mb-6 border-l-4 border-primary pl-4">
                II. Business Activities & Products
              </h3>
              <div className="grid grid-cols-2 gap-6">
                <div className="bg-gray-50 p-6 rounded-xl border border-gray-100">
                  <p className="text-[10px] font-bold text-gray-400 uppercase mb-3">
                    14. Main Business Activities
                  </p>
                  <div className="space-y-4">
                    <div>
                      <p className="text-sm font-bold text-gray-800">
                        {getVal("A-16a") || "N/A"}
                      </p>
                      <p className="text-xs text-gray-500 mt-1">
                        {getVal("A-16b")}
                      </p>
                      <p className="text-[10px] font-bold text-primary mt-1">
                        % OF TURNOVER: {getVal("A-16c")}%
                      </p>
                    </div>
                  </div>
                </div>
                <div className="bg-gray-50 p-6 rounded-xl border border-gray-100">
                  <p className="text-[10px] font-bold text-gray-400 uppercase mb-3">
                    15. Products/Services Sold
                  </p>
                  <div className="space-y-4">
                    <div>
                      <p className="text-sm font-bold text-gray-800">
                        {getVal("A-17a") || "N/A"}
                      </p>
                      <p className="text-xs text-gray-500 mt-1">
                        NIC CODE: {getVal("A-17b")}
                      </p>
                      <p className="text-[10px] font-bold text-primary mt-1">
                        % OF TURNOVER: {getVal("A-17c")}%
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div>
              <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 mb-6 border-l-4 border-primary pl-4">
                III. Operations & Markets
              </h3>
              <div className="bg-gray-50 p-8 rounded-xl border border-gray-100">
                <div className="grid grid-cols-2 gap-12">
                  <div>
                    <p className="text-[10px] font-bold text-gray-400 uppercase mb-4">
                      16. Locations (Plants/Offices)
                    </p>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="bg-white p-3 rounded border text-center">
                        <span className="block text-2xl font-bold">
                          {getVal("A-18a")}
                        </span>
                        <span className="text-[9px] text-gray-400 uppercase font-bold tracking-tighter">
                          Plants (India)
                        </span>
                      </div>
                      <div className="bg-white p-3 rounded border text-center">
                        <span className="block text-2xl font-bold">
                          {getVal("A-18b")}
                        </span>
                        <span className="text-[9px] text-gray-400 uppercase font-bold tracking-tighter">
                          Offices (India)
                        </span>
                      </div>
                      <div className="bg-white p-3 rounded border text-center">
                        <span className="block text-2xl font-bold">
                          {getVal("A-18c")}
                        </span>
                        <span className="text-[9px] text-gray-400 uppercase font-bold tracking-tighter">
                          Plants (Intl)
                        </span>
                      </div>
                      <div className="bg-white p-3 rounded border text-center">
                        <span className="block text-2xl font-bold">
                          {getVal("A-18d")}
                        </span>
                        <span className="text-[9px] text-gray-400 uppercase font-bold tracking-tighter">
                          Offices (Intl)
                        </span>
                      </div>
                    </div>
                  </div>
                  <div>
                    <p className="text-[10px] font-bold text-gray-400 uppercase mb-4">
                      17. Markets Served
                    </p>
                    <div className="space-y-4">
                      <div className="grid grid-cols-2 gap-4">
                        <div className="bg-white p-3 rounded border">
                          <span className="text-[9px] text-gray-400 uppercase font-bold block mb-1">
                            States/UTs Served
                          </span>
                          <span className="text-xl font-bold">
                            {Number(getVal("A-19a") || 0) +
                              Number(getVal("A-19b") || 0)}
                          </span>
                        </div>
                        <div className="bg-white p-3 rounded border">
                          <span className="text-[9px] text-gray-400 uppercase font-bold block mb-1">
                            Countries Served
                          </span>
                          <span className="text-xl font-bold">
                            {getVal("A-19c")}
                          </span>
                        </div>
                      </div>
                      <div className="bg-white p-4 rounded border">
                        <span className="text-[9px] text-gray-400 uppercase font-bold block mb-2">
                          Customer Types
                        </span>
                        <p className="text-xs font-medium leading-relaxed">
                          {getVal("A-19d") ||
                            "Information not available in disclosure."}
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-8">
              <div>
                <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 mb-6 border-l-4 border-primary pl-4">
                  V. Subsidiaries & Associates
                </h3>
                <div className="bg-gray-50 p-6 rounded-xl border border-gray-100 h-full">
                  <p className="text-[10px] font-bold text-gray-400 uppercase mb-4">
                    21. Holding / Subsidiary Summary
                  </p>
                  <div className="space-y-3">
                    {[
                      ["Total Subsidiaries", getVal("A-23a")],
                      ["Associate Companies", getVal("A-23b")],
                      ["Joint Ventures", getVal("A-23c")],
                    ].map(([label, val]) => (
                      <div
                        key={label}
                        className="flex justify-between items-center text-sm border-b pb-2 last:border-0"
                      >
                        <span className="text-gray-600">{label}</span>
                        <span className="font-bold text-primary">
                          {val || "0"}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
              <div>
                <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 mb-6 border-l-4 border-primary pl-4">
                  VI. CSR & Financials
                </h3>
                <div className="bg-gray-50 p-6 rounded-xl border border-gray-100 h-full">
                  <p className="text-[10px] font-bold text-gray-400 uppercase mb-4">
                    22. Financial Disclosures
                  </p>
                  <div className="grid grid-cols-2 gap-4 mb-6">
                    <div>
                      <p className="text-[10px] font-bold text-gray-400 uppercase mb-1">
                        Turnover
                      </p>
                      <p className="text-lg font-bold text-gray-800">
                        ₹ {getVal("A-24b") || "0"}
                      </p>
                    </div>
                    <div>
                      <p className="text-[10px] font-bold text-gray-400 uppercase mb-1">
                        Net Worth
                      </p>
                      <p className="text-lg font-bold text-gray-800">
                        ₹ {getVal("A-24c") || "0"}
                      </p>
                    </div>
                  </div>
                  <div className="pt-4 border-t">
                    <p className="text-[10px] font-bold text-gray-400 uppercase mb-1">
                      CSR Application (Section 135)
                    </p>
                    <p className="text-sm font-bold text-primary italic">
                      {getVal("A-24a") === "Yes"
                        ? "Applicable"
                        : "Not Applicable"}
                    </p>
                  </div>
                </div>
              </div>
            </div>

            <div>
              <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 mb-6 border-l-4 border-primary pl-4">
                IV. Employees & Performance
              </h3>
              <div className="grid grid-cols-3 gap-4 mb-6">
                <div className="border p-4 rounded-xl text-center shadow-sm">
                  <p className="text-2xl font-bold text-primary">
                    {getVal("A-21a")}%
                  </p>
                  <p className="text-[10px] font-bold text-gray-400 uppercase">
                    21. Board Diversity
                  </p>
                </div>
                <div className="border p-4 rounded-xl text-center shadow-sm">
                  <p className="text-2xl font-bold text-primary">
                    {getVal("A-21b")}%
                  </p>
                  <p className="text-[10px] font-bold text-gray-400 uppercase">
                    21. KMP Diversity
                  </p>
                </div>
                <div className="border p-4 rounded-xl text-center shadow-sm">
                  <p className="text-2xl font-bold text-orange-600">
                    {getVal("A-22a")}%
                  </p>
                  <p className="text-[10px] font-bold text-gray-400 uppercase">
                    22. Emp. Turnover
                  </p>
                </div>
              </div>

              <p className="text-[10px] font-bold text-gray-400 uppercase mb-4 px-1">
                20. Employee & Worker Details (Permanent)
              </p>
              <div className="overflow-x-auto border rounded-xl shadow-sm">
                <table className="w-full text-sm text-left">
                  <thead className="bg-[#fcfdfe] border-b text-gray-500 font-bold uppercase text-[10px] tracking-widest">
                    <tr>
                      <th className="p-4">Particulars</th>
                      <th className="p-4">Male No.</th>
                      <th className="p-4">Female No.</th>
                      <th className="p-4">Total</th>
                      <th className="p-4">Female %</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y text-gray-700">
                    <tr>
                      <td className="p-4 font-bold text-gray-900 underline decoration-primary decoration-2 underline-offset-4">
                        Employees
                      </td>
                      <td className="p-4">{getVal("A-20-01") || "0"}</td>
                      <td className="p-4">{getVal("A-20-02") || "0"}</td>
                      <td className="p-4 font-bold">
                        {getVal("A-20-03") || "0"}
                      </td>
                      <td className="p-4 font-bold text-primary">
                        {getVal("A-20-03")
                          ? (
                              (Number(getVal("A-20-02")) /
                                Number(getVal("A-20-03"))) *
                              100
                            ).toFixed(1) + "%"
                          : "0%"}
                      </td>
                    </tr>
                    <tr>
                      <td className="p-4 font-bold text-gray-900 underline decoration-orange-400 decoration-2 underline-offset-4">
                        Workers
                      </td>
                      <td className="p-4">{getVal("A-20-07") || "0"}</td>
                      <td className="p-4">{getVal("A-20-08") || "0"}</td>
                      <td className="p-4 font-bold">
                        {getVal("A-20-09") || "0"}
                      </td>
                      <td className="p-4 font-bold text-orange-600">
                        {getVal("A-20-09")
                          ? (
                              (Number(getVal("A-20-08")) /
                                Number(getVal("A-20-09"))) *
                              100
                            ).toFixed(1) + "%"
                          : "0%"}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            <div>
              <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 mb-6 border-l-4 border-primary pl-4">
                VII. Transparency & Grievances
              </h3>
              <div className="grid grid-cols-4 gap-4">
                {[
                  ["Communities", "A-25-01"],
                  ["Investors", "A-25-04"],
                  ["Employees", "A-25-07"],
                  ["Customers", "A-25-10"],
                ].map(([label, id]) => (
                  <div
                    key={id}
                    className="bg-gray-50 p-4 rounded-xl border text-center"
                  >
                    <p className="text-[10px] font-bold text-gray-400 uppercase mb-2">
                      {label}
                    </p>
                    <div
                      className={`text-xs font-bold py-1 rounded inline-block px-3 ${getVal(id) === "Yes" ? "bg-green-100 text-green-700" : "bg-red-50 text-red-600"}`}
                    >
                      {getVal(id) === "Yes"
                        ? "MECHANISM ACTIVE"
                        : "NO MECHANISM"}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 mb-6 border-l-4 border-primary pl-4">
                VIII. Material Responsible Business Conduct Issues
              </h3>
              <div className="bg-indigo-50/50 p-6 rounded-xl border border-indigo-100">
                <p className="text-[10px] font-bold text-indigo-500 uppercase mb-4 tracking-widest">
                  26. Material Topics Identified
                </p>
                <div className="flex flex-wrap gap-3">
                  {getVal("A-26") && getVal("A-26") !== "na" ? (
                    getVal("A-26")
                      .split(",")
                      .map((topic, i) => (
                        <span
                          key={i}
                          className="bg-white border border-indigo-200 text-indigo-900 px-4 py-2 rounded-lg text-sm font-bold shadow-sm"
                        >
                          {topic.trim()}
                        </span>
                      ))
                  ) : (
                    <span className="text-gray-500 font-medium italic text-sm">
                      No material topics disclosed.
                    </span>
                  )}
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* PAGE 3: SECTION B - MANAGEMENT DISCLOSURES */}
        <section className="p-16 min-h-[1200px] page-break-after-always">
          <header className="mb-12 border-b-2 border-gray-100 pb-8">
            <p className="text-primary font-bold uppercase tracking-widest text-sm mb-2">
              Section B
            </p>
            <h2 className="text-4xl font-bold text-gray-900">
              Management & Process Disclosures
            </h2>
            <p className="text-gray-500 mt-2">
              Policy commitments, governance, and review mechanisms for
              sustainability.
            </p>
          </header>

          <div className="space-y-12">
            <div>
              <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 mb-6 border-l-4 border-primary pl-4">
                1. Policy & Management Processes
              </h3>
              <div className="overflow-x-auto border rounded-xl overflow-hidden">
                <table className="w-full text-sm text-left">
                  <thead className="bg-[#fcfdfe] border-b text-[10px] font-bold uppercase text-gray-500 tracking-widest">
                    <tr>
                      <th className="p-4 border-r">Principle / Question</th>
                      <th className="p-4 text-center border-r">P1</th>
                      <th className="p-4 text-center border-r">P2</th>
                      <th className="p-4 text-center border-r">P3</th>
                      <th className="p-4 text-center border-r">P4</th>
                      <th className="p-4 text-center border-r">P5</th>
                      <th className="p-4 text-center border-r">P6</th>
                      <th className="p-4 text-center border-r">P7</th>
                      <th className="p-4 text-center border-r">P8</th>
                      <th className="p-4 text-center">P9</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y text-gray-700">
                    <tr className="bg-white">
                      <td className="p-4 font-semibold border-r">
                        a. Whether policy covers Principle
                      </td>
                      {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((p) => (
                        <td key={p} className="p-4 text-center border-r">
                          {getVal(`B-01a-P${p}`) === "Yes" ? "Y" : "N"}
                        </td>
                      ))}
                    </tr>
                    <tr className="bg-gray-50/40">
                      <td className="p-4 font-semibold border-r">
                        b. Board Approved Policy
                      </td>
                      {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((p) => (
                        <td key={p} className="p-4 text-center border-r">
                          {getVal(`B-01b-P${p}`) === "Yes" ? "Y" : "N"}
                        </td>
                      ))}
                    </tr>
                  </tbody>
                </table>
              </div>

              <div className="mt-8 grid grid-cols-2 gap-8">
                <div className="space-y-4">
                  <div className="p-4 bg-gray-50 border rounded-xl">
                    <p className="text-[10px] font-bold text-gray-400 uppercase mb-1">
                      C. Web Link for Policies
                    </p>
                    <p className="text-xs text-primary font-medium break-all">
                      {getVal("B-01c") || "N/A"}
                    </p>
                  </div>
                  <div className="p-4 bg-gray-50 border rounded-xl">
                    <p className="text-[10px] font-bold text-gray-400 uppercase mb-1">
                      2. Implementation of Procedures
                    </p>
                    <p className="text-xs font-medium">
                      {getVal("B-02") === "Yes"
                        ? "Policies translated to specific procedures"
                        : "Procedures pending formalization"}
                    </p>
                  </div>
                </div>
                <div className="space-y-4">
                  <div className="p-4 bg-gray-50 border rounded-xl">
                    <p className="text-[10px] font-bold text-gray-400 uppercase mb-1">
                      3. Value Chain Coverage
                    </p>
                    <p className="text-xs font-medium">
                      {getVal("B-03") === "Yes"
                        ? "Extended to value chain partners"
                        : "Restricted to standalone operations"}
                    </p>
                  </div>
                  <div className="p-4 bg-gray-50 border rounded-xl">
                    <p className="text-[10px] font-bold text-gray-400 uppercase mb-1">
                      4. National/International Codes Adopted
                    </p>
                    <p className="text-xs font-medium italic">
                      {getVal("B-04") || "None reported"}
                    </p>
                  </div>
                </div>
              </div>
            </div>

            <div>
              <h3 className="text-xs font-bold uppercase tracking-widest text-gray-400 mb-6 border-l-4 border-primary pl-4">
                2. Governance, Leadership and Oversight
              </h3>
              <div className="bg-[#fcfdfe] border rounded-2xl overflow-hidden shadow-sm">
                <div className="p-8">
                  <div className="grid grid-cols-1 divide-y divide-gray-100">
                    {[
                      [
                        "8. Board/Comm. responsible for ESG",
                        `${getVal("B-08")} - ${getVal("B-08a")}`,
                      ],
                      ["9. Sustainability Committee details", getVal("B-09b")],
                      ["10. Review frequency by Director", getVal("B-10a")],
                      ["11. Independent Assessment Agency", getVal("B-11a")],
                    ].map(([label, val]) => (
                      <div
                        key={label}
                        className="grid grid-cols-5 py-5 items-start"
                      >
                        <span className="col-span-2 text-xs font-bold text-gray-500 uppercase tracking-tight pr-6">
                          {label}
                        </span>
                        <span className="col-span-3 text-sm font-medium text-gray-900">
                          {val || "Not Disclosed"}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
              <div className="mt-8 p-8 bg-primary/5 border border-primary/10 rounded-2xl">
                <p className="text-[10px] font-bold text-primary uppercase mb-2">
                  7. Director\'s Statement on ESG Performance
                </p>
                <p className="text-sm font-serif italic text-gray-800 leading-relaxed">
                  "
                  {getVal("B-07") ||
                    "The entity remains committed to sustainable value creation for all stakeholders, ensuring ethical governance and environmental stewardship are at the core of our business strategy."}
                  "
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* SECTION C: PERFORMANCE DISCLOSURES */}
        <section className="p-16 min-h-[1200px]">
          <header className="mb-12 border-b-2 border-primary pb-8">
            <p className="text-primary font-bold uppercase tracking-widest text-sm mb-2">
              Section C
            </p>
            <h2 className="text-4xl font-bold text-gray-900">
              Principle-Wise Performance
            </h2>
          </header>

          <div className="space-y-12">
            {data
              .filter((s) => s.id.startsWith("p"))
              .map((principle, pIdx) => (
                <div
                  key={principle.id}
                  className={`bg-gray-50 p-8 rounded-2xl border border-gray-100 shadow-sm ${pIdx % 3 === 0 && pIdx !== 0 ? "page-break-before-always" : ""}`}
                >
                  <div className="flex items-center gap-4 mb-6">
                    <div className="w-12 h-12 bg-primary text-white rounded-xl flex items-center justify-center font-bold text-lg uppercase shadow-lg">
                      {principle.id}
                    </div>
                    <div>
                      <h3 className="text-2xl font-bold text-gray-900">
                        {principle.name}
                      </h3>
                      <p className="text-[10px] font-bold text-primary uppercase tracking-widest bg-white/50 px-2 py-0.5 rounded border border-primary/10 inline-block mt-1">
                        Performance Metrics
                      </p>
                    </div>
                  </div>

                  <div className="space-y-6">
                    {principle.questions.map((q, idx) => (
                      <div
                        key={idx}
                        className="bg-white p-6 rounded-xl border border-gray-100 shadow-sm transition-all hover:border-primary/20"
                      >
                        <p className="text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-4 border-b pb-2">
                          {q.question}
                        </p>
                        <div className="grid grid-cols-2 gap-6">
                          {q.fields.map((f) => (
                            <div key={f.id}>
                              <p className="text-xs text-gray-500 mb-1">
                                {f.name}
                              </p>
                              <p className="text-xl font-bold text-gray-900">
                                {getVal(f.id) || "Not Disclosed"}
                                <span className="text-[10px] font-normal text-gray-400 ml-1.5 uppercase">
                                  {f.unit !== "–" ? f.unit : ""}
                                </span>
                              </p>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
          </div>
        </section>

        {/* Footer for all pages */}
        <div className="p-8 text-center text-gray-400 text-[10px] uppercase tracking-widest mt-auto">
          Confidential · Generated by BRSR Studio AI Agent
        </div>
      </div>

      <style>{`
        @media print {
          body { background: white; }
          .page-break-after-always { page-break-after: always; }
          .page-break-before-always { page-break-before: always; }
          @page { margin: 0; }
        }
      `}</style>
    </div>
  );
}
