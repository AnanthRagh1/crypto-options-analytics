"use client";
import { useState } from "react";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

export default function GreeksGraph({ data, title }: { data: any[], title: string }) {
  const [activeGreek, setActiveGreek] = useState<"delta" | "gamma" | "theta" | "vega">("delta");
  
  if (!data || data.length === 0) return null;

  const colors = {
    delta: "#3b82f6",
    gamma: "#8b5cf6",
    theta: "#ef4444",
    vega: "#10b981"
  };

  return (
    <div className="w-full h-full p-4 flex flex-col">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-sm text-neutral-400 uppercase tracking-wider">{title} - The Greeks</h3>
        <div className="flex space-x-2">
          {(["delta", "gamma", "theta", "vega"] as const).map(greek => (
            <button
              key={greek}
              onClick={() => setActiveGreek(greek)}
              className={`px-3 py-1 text-xs font-bold uppercase transition-colors rounded ${activeGreek === greek ? 'bg-neutral-700 text-white' : 'text-neutral-500 hover:text-neutral-300'}`}
              style={activeGreek === greek ? { backgroundColor: colors[greek] } : {}}
            >
              {greek}
            </button>
          ))}
        </div>
      </div>
      <div className="flex-1 w-full min-h-0">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 5, right: 20, left: 20, bottom: 25 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#262626" />
            <XAxis 
              dataKey="strike" 
              stroke="#525252" 
              tickFormatter={(val) => `$${val}`}
              label={{ value: 'Strike Price', position: 'bottom', offset: 0, fill: '#a3a3a3' }} 
            />
            <YAxis 
              stroke="#525252" 
              label={{ value: activeGreek.toUpperCase(), angle: -90, position: 'insideLeft', fill: '#a3a3a3' }}
            />
            <Tooltip 
              contentStyle={{ backgroundColor: '#171717', borderColor: '#404040', color: '#e5e5e5' }}
              itemStyle={{ color: '#e5e5e5' }}
              formatter={(value: any) => Number(value).toFixed(4)}
            />
            <Line type="monotone" dataKey={activeGreek} stroke={colors[activeGreek]} strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
