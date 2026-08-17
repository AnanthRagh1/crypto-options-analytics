"use client";
import PlotlyWrapper from './PlotlyWrapper';

export default function PnlSurface3DGraph({ data, title }: { data: any, title: string }) {
  if (!data || !data.x || !data.y || !data.z) return null;

  return (
    <div className="w-full h-full p-4 flex flex-col">
      <h3 className="text-sm text-neutral-400 uppercase tracking-wider mb-2">{title}</h3>
      <div className="text-xs text-neutral-500 mb-2">
        Strike: ${data.strike?.toLocaleString()} | Entry Premium: ${data.entry_price?.toFixed(2)} | Current Underlying: ${data.current_price?.toLocaleString()}
      </div>
      <div className="flex-1 w-full min-h-0">
        <PlotlyWrapper
          data={[
            {
              z: data.z,
              x: data.x,
              y: data.y,
              type: 'surface',
              colorscale: [
                [0, '#ef4444'],
                [0.35, '#f97316'],
                [0.5, '#404040'],
                [0.65, '#22c55e'],
                [1, '#10b981']
              ],
              colorbar: { title: 'P&L ($)', tickprefix: '$' }
            }
          ]}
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
              camera: { eye: { x: 1.5, y: -1.5, z: 0.5 } }
            }
          }}
          useResizeHandler={true}
          style={{ width: "100%", height: "100%" }}
        />
      </div>
    </div>
  );
}
