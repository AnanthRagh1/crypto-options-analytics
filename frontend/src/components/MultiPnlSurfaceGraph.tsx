"use client";
import PlotlyWrapper from './PlotlyWrapper';

const SURFACE_COLORS: [string, string][] = [
  ['rgba(59, 130, 246, 0.7)', 'rgba(59, 130, 246, 1)'],   // Blue
  ['rgba(239, 68, 68, 0.7)', 'rgba(239, 68, 68, 1)'],     // Red
  ['rgba(16, 185, 129, 0.7)', 'rgba(16, 185, 129, 1)'],    // Green
  ['rgba(245, 158, 11, 0.7)', 'rgba(245, 158, 11, 1)'],    // Amber
  ['rgba(139, 92, 246, 0.7)', 'rgba(139, 92, 246, 1)'],    // Purple
];

export default function MultiPnlSurfaceGraph({ data, title }: { data: any, title: string }) {
  if (!data || !data.x || !data.y || !data.surfaces || data.surfaces.length === 0) return null;

  const traces = data.surfaces.map((surface: any, idx: number) => {
    const [surfColor, lineColor] = SURFACE_COLORS[idx % SURFACE_COLORS.length];
    return {
      z: surface.z,
      x: data.x,
      y: data.y,
      type: 'surface',
      name: `$${surface.strike.toLocaleString()} (entry: $${surface.entry_price.toFixed(2)})`,
      showscale: idx === 0,
      opacity: 0.75,
      colorscale: [
        [0, surfColor],
        [1, lineColor]
      ],
      colorbar: idx === 0 ? { title: 'P&L ($)', tickprefix: '$', len: 0.5 } : undefined,
      showlegend: true,
      hovertemplate: 
        `<b>$${surface.strike.toLocaleString()} Strike</b><br>` +
        `Underlying: $%{x:,.0f}<br>` +
        `Days to Expiry: %{y:.0f}<br>` +
        `P&L: $%{z:.2f}<extra></extra>`
    };
  });

  return (
    <div className="w-full h-full p-4 flex flex-col">
      <h3 className="text-sm text-neutral-400 uppercase tracking-wider mb-1">{title}</h3>
      <div className="text-xs text-neutral-500 mb-2 flex flex-wrap gap-4">
        {data.surfaces.map((s: any, idx: number) => (
          <span key={idx} className="flex items-center">
            <span 
              className="inline-block w-3 h-3 rounded-sm mr-1.5" 
              style={{ backgroundColor: SURFACE_COLORS[idx % SURFACE_COLORS.length][1] }}
            />
            ${s.strike.toLocaleString()} (premium: ${s.entry_price.toFixed(2)})
          </span>
        ))}
        <span className="text-neutral-600">| Current: ${data.current_price?.toLocaleString()}</span>
      </div>
      <div className="flex-1 w-full min-h-0">
        <PlotlyWrapper
          data={traces}
          layout={{
            autosize: true,
            margin: { l: 0, r: 0, b: 0, t: 0 },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            font: { color: '#a3a3a3' },
            scene: {
              xaxis: { title: { text: 'Underlying Price ($)', font: { color: 'white', size: 14 } }, tickprefix: '$', tickfont: { size: 10 } },
              yaxis: { title: { text: 'Days to Expiry', font: { color: 'white', size: 14 } }, autorange: 'reversed', tickfont: { size: 10 } },
              zaxis: { title: { text: 'Profit / Loss ($)', font: { color: 'white', size: 14 } }, tickprefix: '$', tickfont: { size: 10 } },
              camera: { eye: { x: 1.8, y: -1.8, z: 0.6 } }
            },
            legend: {
              x: 0,
              y: 1,
              font: { color: '#e5e5e5', size: 11 },
              bgcolor: 'rgba(23,23,23,0.8)',
              bordercolor: '#404040',
              borderwidth: 1
            }
          }}
          useResizeHandler={true}
          style={{ width: "100%", height: "100%" }}
        />
      </div>
    </div>
  );
}
