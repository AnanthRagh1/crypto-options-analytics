"use client";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

export default function TheoreticalPriceGraph({ data, title }: { data: any[], title: string }) {
  if (!data || data.length === 0) return null;

  return (
    <div className="w-full h-full p-4 flex flex-col">
      <h3 className="text-sm text-neutral-400 uppercase tracking-wider mb-4">{title} - Theoretical BS vs Market Ask</h3>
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
              tickFormatter={(val) => `$${val}`}
              label={{ value: 'Premium ($)', angle: -90, position: 'insideLeft', fill: '#a3a3a3' }}
            />
            <Tooltip 
              contentStyle={{ backgroundColor: '#171717', borderColor: '#404040', color: '#e5e5e5' }}
              itemStyle={{ color: '#e5e5e5' }}
              formatter={(value: any) => `$${Number(value).toFixed(2)}`}
            />
            <Legend wrapperStyle={{ paddingTop: '20px' }} />
            <Line type="monotone" dataKey="ask" stroke="#3b82f6" strokeWidth={2} name="Market Ask" dot={false} />
            <Line type="monotone" dataKey="bs_price" stroke="#ef4444" strokeWidth={2} strokeDasharray="5 5" name="Black-Scholes Theoretical" dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
