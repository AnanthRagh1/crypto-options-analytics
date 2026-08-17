"use client";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ReferenceLine } from 'recharts';

export default function TrajectoryGraph({ data, scenarios, title }: { data: any[], scenarios: number[], title: string }) {
  if (!data || data.length === 0) return null;

  // Group data by Days_To_Expiry so each day is a row, with scenarios as columns
  // Recharts expects: { name: 'Day 10', 'Scenario_A': 500, 'Scenario_B': 1000 }
  
  const groupedData: any = {};
  data.forEach(item => {
    const day = item.Days_To_Expiry;
    if (!groupedData[day]) {
      groupedData[day] = { day: day };
    }
    groupedData[day][item.Price_Scenario] = item.Settlement_Amount;
  });

  // Convert to array and sort descending (time goes from 30 down to 0)
  const chartData = Object.values(groupedData).sort((a: any, b: any) => b.day - a.day);
  
  // Extract unique scenario keys
  const scenarioKeys = Array.from(new Set(data.map(item => item.Price_Scenario)));

  const colors = ["#ef4444", "#f97316", "#eab308", "#22c55e", "#06b6d4", "#3b82f6"];

  return (
    <div className="w-full h-96 bg-neutral-900 border border-neutral-800 p-4">
      <h3 className="text-sm text-neutral-400 mb-4 uppercase tracking-wider">{title}</h3>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 20, right: 30, left: 50, bottom: 25 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#262626" />
          <XAxis 
            dataKey="day" 
            stroke="#525252" 
            label={{ value: 'Days to Expiry', position: 'bottom', offset: 0, fill: '#a3a3a3' }} 
            reversed={true} // High to low
          />
          <YAxis 
            stroke="#525252" 
            tickFormatter={(value) => `$${value}`}
            label={{ value: 'Net Settlement / Profit ($)', angle: -90, position: 'left', offset: -35, fill: '#a3a3a3' }}
          />
          <Tooltip 
            contentStyle={{ backgroundColor: '#171717', borderColor: '#404040', color: '#e5e5e5' }}
            itemStyle={{ color: '#e5e5e5' }}
          />
          <Legend wrapperStyle={{ paddingTop: '20px' }} />
          <ReferenceLine y={0} stroke="#ef4444" strokeDasharray="3 3" />
          
          {scenarioKeys.map((scenario: any, idx: number) => (
            <Line 
              key={scenario} 
              type="monotone" 
              dataKey={scenario} 
              stroke={colors[idx % colors.length]} 
              strokeWidth={2}
              dot={{ r: 2, fill: colors[idx % colors.length] }}
              activeDot={{ r: 6 }} 
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
