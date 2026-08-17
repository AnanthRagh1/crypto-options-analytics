"use client";
import PlotlyWrapper from './PlotlyWrapper';

export default function MonteCarloGraph({ data, title }: { data: any[], title: string }) {
  if (!data || data.length === 0) return null;

  // data is an array of traces
  const traces = data.map((trace: any, idx: number) => ({
    x: trace.x,
    y: trace.y,
    mode: 'lines',
    type: 'scatter',
    line: { width: 1, color: `rgba(59, 130, 246, 0.3)` },
    showlegend: false,
    hoverinfo: 'none'
  }));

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
              title: 'Net Profit / Loss ($)',
              gridcolor: '#262626',
              zeroline: true,
              zerolinecolor: '#ef4444',
              zerolinewidth: 2
            }
          }}
          useResizeHandler={true}
          style={{ width: "100%", height: "100%" }}
        />
      </div>
    </div>
  );
}
