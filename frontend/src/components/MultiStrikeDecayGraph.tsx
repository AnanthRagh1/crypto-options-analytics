"use client";
import PlotlyWrapper from './PlotlyWrapper';

export default function MultiStrikeDecayGraph({ data, title }: { data: any[], title: string }) {
  if (!data || data.length === 0) return null;

  // data is an array of dicts: [{'Days_To_Expiry': 30, 'Strike_50000': 1500, 'Strike_55000': 1200}, ...]
  // We need to convert it into an array of traces
  const strikes = Object.keys(data[0]).filter(k => k.startsWith('Strike_'));
  
  const xVals = data.map(d => d.Days_To_Expiry);
  
  const traces = strikes.map(strikeKey => {
    return {
      x: xVals,
      y: data.map(d => d[strikeKey]),
      mode: 'lines',
      type: 'scatter',
      name: strikeKey.replace('_', ' $'),
      line: { width: 2 }
    };
  });

  return (
    <div className="w-full h-full p-4 flex flex-col">
      <h3 className="text-sm text-neutral-400 uppercase tracking-wider mb-2">{title}</h3>
      <div className="flex-1 w-full min-h-0">
        <PlotlyWrapper
          data={traces}
          layout={{
            autosize: true,
            margin: { l: 50, r: 20, b: 40, t: 10 },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            font: { color: '#a3a3a3' },
            xaxis: { 
              title: 'Days to Expiry',
              autorange: 'reversed',
              gridcolor: '#262626'
            },
            yaxis: { 
              title: 'Theoretical Premium ($)',
              gridcolor: '#262626'
            },
            legend: {
              orientation: "h",
              yanchor: "bottom",
              y: 1.02,
              xanchor: "right",
              x: 1
            }
          }}
          useResizeHandler={true}
          style={{ width: "100%", height: "100%" }}
        />
      </div>
    </div>
  );
}
