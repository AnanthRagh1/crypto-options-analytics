"use client";
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';

export default function OptionsScatterPlot({ data }: { data: any[] }) {
  if (!data || data.length === 0) return null;

  // We want to map:
  // X: Strike
  // Y: Projected ROI %
  // Z (Size): Contracts bought or Premium
  // Color: Expiry Date

  const uniqueExpiries = Array.from(new Set(data.map(d => d.expiration)));
  const colors = ["#ef4444", "#f97316", "#eab308", "#22c55e", "#06b6d4", "#3b82f6", "#8b5cf6", "#d946ef"];

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="bg-neutral-900 border border-neutral-700 p-3 text-xs text-neutral-300">
          <p className="font-bold text-white mb-1">{data.expiration} Call</p>
          <p>Strike: <span className="text-white">${data.strike}</span></p>
          <p>Premium: <span className="text-white">${data.current_ask.toFixed(2)}</span></p>
          <p>ROI: <span className="text-green-400">+{data.projected_roi_pct.toFixed(2)}%</span></p>
          <p>Contracts: <span className="text-white">{data.contracts_bought}</span></p>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="w-full h-[400px] bg-neutral-900 border border-neutral-800 p-4">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-sm text-neutral-400 uppercase tracking-wider">All Options Universe (Strike vs. ROI)</h3>
        <div className="flex space-x-3 text-xs">
          {uniqueExpiries.map((exp: any, i: number) => (
            <div key={exp} className="flex items-center">
              <div className="w-3 h-3 rounded-full mr-1" style={{ backgroundColor: colors[i % colors.length] }}></div>
              <span className="text-neutral-400">{exp}</span>
            </div>
          ))}
        </div>
      </div>
      
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ top: 10, right: 20, bottom: 20, left: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#262626" />
          <XAxis 
            type="number" 
            dataKey="strike" 
            name="Strike Price" 
            stroke="#525252"
            tickFormatter={(val) => `$${val}`}
            label={{ value: 'Strike Price', position: 'insideBottom', offset: -10, fill: '#737373' }} 
            domain={['dataMin - 1000', 'dataMax + 1000']}
          />
          <YAxis 
            type="number" 
            dataKey="projected_roi_pct" 
            name="Projected ROI (%)" 
            stroke="#525252"
            tickFormatter={(val) => `${val}%`}
            label={{ value: 'Projected ROI (%)', angle: -90, position: 'insideLeft', offset: 0, fill: '#737373' }}
            domain={[0, 'dataMax']}
          />
          <Tooltip content={<CustomTooltip />} cursor={{ strokeDasharray: '3 3', stroke: '#525252' }} />
          
          <Scatter name="Options" data={data} fill="#8884d8">
            {data.map((entry, index) => {
              const expIndex = uniqueExpiries.indexOf(entry.expiration);
              return <Cell key={`cell-${index}`} fill={colors[expIndex % colors.length]} />;
            })}
          </Scatter>
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  );
}
