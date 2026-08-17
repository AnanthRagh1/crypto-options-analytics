"use client";
import { useState } from 'react';
import { Maximize2, X } from 'lucide-react';

export default function ExpandableGraphWrapper({ children, title }: { children: React.ReactNode, title?: string }) {
  const [isExpanded, setIsExpanded] = useState(false);

  if (isExpanded) {
    return (
      <div className="fixed inset-0 z-50 bg-neutral-950 flex flex-col p-4 md:p-8 overflow-hidden">
        <div className="flex justify-between items-center mb-4 pb-2 border-b border-neutral-800">
          <h2 className="text-xl font-bold text-white uppercase tracking-widest">{title}</h2>
          <button 
            onClick={() => setIsExpanded(false)} 
            className="p-2 hover:bg-neutral-800 rounded text-neutral-400 hover:text-white transition-colors flex items-center"
          >
            <X className="h-6 w-6 mr-2" /> CLOSE FULLSCREEN
          </button>
        </div>
        <div className="flex-1 w-full h-full relative min-h-0 bg-neutral-900 border border-neutral-800 rounded-lg">
          {children}
        </div>
      </div>
    );
  }

  return (
    <div className="relative group w-full h-full border border-neutral-800 rounded bg-neutral-900">
      <div className="absolute top-2 right-2 z-10 flex space-x-2">
        <button 
          onClick={() => setIsExpanded(true)}
          className="p-1.5 bg-neutral-800/80 hover:bg-neutral-700 text-neutral-300 rounded opacity-0 group-hover:opacity-100 transition-opacity flex items-center shadow-lg border border-neutral-700"
          title="View Fullscreen"
        >
          <Maximize2 className="h-4 w-4 mr-1" />
          <span className="text-[10px] uppercase font-bold tracking-wider">Expand</span>
        </button>
      </div>
      {children}
    </div>
  );
}
