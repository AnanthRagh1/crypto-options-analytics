"use client";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts';

interface SmileData {
  strikes: number[];
  implied_vols: number[];
  market_prices: number[];
  current_price: number;
}

export default function SmileGraph({ data, title }: { data: SmileData; title?: string }) {
  if (!data || !data.strikes || data.strikes.length === 0) {
    return (
      <div className="w-full h-full flex items-center justify-center bg-neutral-900 border border-neutral-800 text-neutral-600 text-xs uppercase tracking-widest">
        Not enough liquid strikes to solve a smile
      </div>
    );
  }

  const points = data.strikes.map((strike, i) => ({
    strike,
    iv_pct: data.implied_vols[i] * 100,
    market_price: data.market_prices[i],
  }));

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const p = payload[0].payload;
      return (
        <div className="bg-neutral-900 border border-neutral-700 p-3 text-xs text-neutral-300">
          <p className="font-bold text-white mb-1">Strike ${p.strike.toLocaleString()}</p>
          <p>Solved IV: <span className="text-blue-400">{p.iv_pct.toFixed(2)}%</span></p>
          <p>Market Price: <span className="text-white">${p.market_price.toFixed(2)}</span></p>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="w-full h-full bg-neutral-900 border border-neutral-800 p-4">
      <h3 className="text-sm text-neutral-400 uppercase tracking-wider mb-4">{title || 'Volatility Smile (Newton-Raphson / Brent Solved)'}</h3>
      <ResponsiveContainer width="100%" height="90%">
        <LineChart data={points} margin={{ top: 10, right: 20, bottom: 20, left: 10 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#262626" />
          <XAxis
            type="number"
            dataKey="strike"
            stroke="#525252"
            tickFormatter={(val) => `$${(val / 1000).toFixed(0)}k`}
            label={{ value: 'Strike Price', position: 'insideBottom', offset: -10, fill: '#737373' }}
            domain={['dataMin', 'dataMax']}
          />
          <YAxis
            type="number"
            stroke="#525252"
            tickFormatter={(val) => `${val.toFixed(0)}%`}
            label={{ value: 'Implied Volatility', angle: -90, position: 'insideLeft', offset: 10, fill: '#737373' }}
          />
          <Tooltip content={<CustomTooltip />} cursor={{ strokeDasharray: '3 3', stroke: '#525252' }} />
          <ReferenceLine
            x={data.current_price}
            stroke="#22c55e"
            strokeDasharray="4 4"
            label={{ value: 'Spot', fill: '#22c55e', position: 'top', fontSize: 10 }}
          />
          <Line type="monotone" dataKey="iv_pct" stroke="#8884d8" strokeWidth={2} dot={{ r: 2 }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
