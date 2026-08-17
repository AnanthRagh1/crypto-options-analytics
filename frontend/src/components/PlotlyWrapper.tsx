"use client";
import dynamic from 'next/dynamic';
import React from 'react';

// Plotly needs access to the window object, so we disable SSR
const Plot = dynamic(() => import('react-plotly.js'), { 
  ssr: false,
  loading: () => <div className="flex items-center justify-center h-full text-neutral-500">Loading Plotly Engine...</div>
});

export default function PlotlyWrapper(props: any) {
  return <Plot {...props} />;
}
