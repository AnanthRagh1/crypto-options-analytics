"use client";
import PlotlyWrapper from './PlotlyWrapper';
import { useState } from 'react';

type ViewMode = 'dominance' | 'both' | 'options' | 'spot';

export default function DominanceSurfaceGraph({ data, title }: { data: any, title: string }) {
  const [viewMode, setViewMode] = useState<ViewMode>('dominance');

  if (!data || !data.x || !data.y || !data.z_dominance) return null;

  const getTraces = () => {
    switch (viewMode) {
      case 'dominance':
        return [{
          z: data.z_dominance,
          x: data.x,
          y: data.y,
          type: 'surface',
          colorscale: [
            [0, '#ef4444'],
            [0.4, '#fbbf24'],
            [0.5, '#404040'],
            [0.6, '#34d399'],
            [1, '#10b981']
          ],
          colorbar: { 
            title: 'Options Edge ($)', 
            tickprefix: '$',
            len: 0.6
          },
          hovertemplate: 
            `Underlying: $%{x:,.0f}<br>` +
            `Days to Expiry: %{y:.0f}<br>` +
            `Options Edge: $%{z:,.2f}<br>` +
            `<extra>Green = Options Win | Red = Spot+Staking Win</extra>`
        }];
      case 'both':
        return [
          {
            z: data.z_options,
            x: data.x,
            y: data.y,
            type: 'surface',
            name: 'Options P&L',
            opacity: 0.7,
            colorscale: [[0, 'rgba(59,130,246,0.6)'], [1, 'rgba(59,130,246,1)']],
            showscale: false
          },
          {
            z: data.z_spot_staking,
            x: data.x,
            y: data.y,
            type: 'surface',
            name: 'Spot + Staking',
            opacity: 0.7,
            colorscale: [[0, 'rgba(16,185,129,0.6)'], [1, 'rgba(16,185,129,1)']],
            showscale: false
          }
        ];
      case 'options':
        return [{
          z: data.z_options,
          x: data.x,
          y: data.y,
          type: 'surface',
          colorscale: 'Blues',
          colorbar: { title: 'Options P&L ($)', tickprefix: '$' }
        }];
      case 'spot':
        return [{
          z: data.z_spot_staking,
          x: data.x,
          y: data.y,
          type: 'surface',
          colorscale: 'Greens',
          colorbar: { title: 'Spot+Staking P&L ($)', tickprefix: '$' }
        }];
    }
  };

  const buttons: { mode: ViewMode; label: string; color: string }[] = [
    { mode: 'dominance', label: 'DOMINANCE MAP', color: '#a855f7' },
    { mode: 'both', label: 'OVERLAID', color: '#6366f1' },
    { mode: 'options', label: 'OPTIONS ONLY', color: '#3b82f6' },
    { mode: 'spot', label: 'SPOT+STAKING ONLY', color: '#10b981' },
  ];

  return (
    <div className="w-full h-full p-4 flex flex-col">
      <div className="flex justify-between items-start mb-2">
        <div>
          <h3 className="text-sm text-neutral-400 uppercase tracking-wider">{title}</h3>
          <div className="text-xs text-neutral-500 mt-1">
            Strike: ${data.strike?.toLocaleString()} | Entry: ${data.entry_price?.toFixed(2)} | 
            Staking APR: {(data.staking_apr * 100).toFixed(1)}% | 
            Investment: ${data.investment?.toLocaleString()} | 
            Current: ${data.current_price?.toLocaleString()}
          </div>
        </div>
        <div className="flex space-x-1">
          {buttons.map(btn => (
            <button
              key={btn.mode}
              onClick={() => setViewMode(btn.mode)}
              className="px-2 py-1 text-[10px] font-bold uppercase rounded transition-all"
              style={{
                backgroundColor: viewMode === btn.mode ? btn.color : 'transparent',
                color: viewMode === btn.mode ? 'white' : '#737373',
                border: `1px solid ${viewMode === btn.mode ? btn.color : '#404040'}`
              }}
            >
              {btn.label}
            </button>
          ))}
        </div>
      </div>
      
      {viewMode === 'dominance' && (
        <div className="flex items-center space-x-4 text-[10px] text-neutral-500 mb-1 px-1">
          <span className="flex items-center"><span className="inline-block w-2.5 h-2.5 rounded-sm mr-1" style={{backgroundColor:'#10b981'}}/>OPTIONS DOMINATE</span>
          <span className="flex items-center"><span className="inline-block w-2.5 h-2.5 rounded-sm mr-1" style={{backgroundColor:'#404040'}}/>BREAKEVEN</span>
          <span className="flex items-center"><span className="inline-block w-2.5 h-2.5 rounded-sm mr-1" style={{backgroundColor:'#ef4444'}}/>SPOT+STAKING DOMINATES</span>
        </div>
      )}

      <div className="flex-1 w-full min-h-0">
        <PlotlyWrapper
          data={getTraces()}
          layout={{
            autosize: true,
            margin: { l: 0, r: 0, b: 0, t: 0 },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            font: { color: '#a3a3a3' },
            scene: {
              xaxis: { title: { text: 'Underlying Price ($)', font: { color: 'white', size: 14 } }, tickprefix: '$', tickfont: { size: 10 } },
              yaxis: { title: { text: 'Days to Expiry', font: { color: 'white', size: 14 } }, autorange: 'reversed', tickfont: { size: 10 } },
              zaxis: { 
                title: { 
                  text: viewMode === 'dominance' ? 'Options Edge ($)' : 'P&L ($)', 
                  font: { color: 'white', size: 14 } 
                }, 
                tickprefix: '$', 
                tickfont: { size: 10 } 
              },
              camera: { eye: { x: 1.6, y: -1.6, z: 0.6 } }
            },
            legend: viewMode === 'both' ? {
              x: 0, y: 1,
              font: { color: '#e5e5e5', size: 12 },
              bgcolor: 'rgba(23,23,23,0.9)',
              bordercolor: '#404040',
              borderwidth: 1
            } : undefined
          }}
          useResizeHandler={true}
          style={{ width: "100%", height: "100%" }}
        />
      </div>
    </div>
  );
}
