"use client";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine, Cell } from 'recharts';

export default function ValuationGraph({ data, title }: { data: any[], title: string }) {
  if (!data || data.length === 0) return null;

  const valuationData = data.map(d => {
    let diff = 0;
    if (d.bs_price > 0 && d.ask > 0) {
      diff = ((d.ask - d.bs_price) / d.bs_price) * 100;
    }
    return {
      strike: d.strike,
      diff: diff,
      ask: d.ask,
      bs_price: d.bs_price
    };
  }).filter(d => d.ask > 0 && d.bs_price > 0);

  return (
    <div className="w-full h-full p-4 flex flex-col">
      <h3 className="text-sm text-neutral-400 uppercase tracking-wider mb-4">{title} - Valuation Premium/Discount (%)</h3>
      <div className="flex-1 w-full min-h-0">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={valuationData} margin={{ top: 5, right: 20, left: 20, bottom: 25 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#262626" />
            <XAxis 
              dataKey="strike" 
              stroke="#525252" 
              tickFormatter={(val) => `$${val}`}
              label={{ value: 'Strike Price', position: 'bottom', offset: 0, fill: '#a3a3a3' }} 
            />
            <YAxis 
              stroke="#525252" 
              tickFormatter={(val) => `${val.toFixed(0)}%`}
            />
            <Tooltip 
              contentStyle={{ backgroundColor: '#171717', borderColor: '#404040', color: '#e5e5e5' }}
              itemStyle={{ color: '#e5e5e5' }}
              formatter={(value: any, name: any, props: any) => {
                if (name === 'diff') return [`${Number(value).toFixed(2)}%`, 'Valuation'];
                return value;
              }}
            />
            <ReferenceLine y={0} stroke="#a3a3a3" />
            <Bar dataKey="diff">
              {valuationData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.diff > 0 ? '#ef4444' : '#10b981'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
