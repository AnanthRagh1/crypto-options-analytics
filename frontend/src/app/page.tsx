"use client";
import { useState, useEffect } from "react";
import axios from "axios";
import TheoreticalPriceGraph from "@/components/TheoreticalPriceGraph";
import GreeksGraph from "@/components/GreeksGraph";
import ValuationGraph from "@/components/ValuationGraph";
import Surface3DGraph from "@/components/Surface3DGraph";
import MonteCarloGraph from "@/components/MonteCarloGraph";
import MultiStrikeDecayGraph from "@/components/MultiStrikeDecayGraph";
import ExpandableGraphWrapper from "@/components/ExpandableGraphWrapper";
import PnlSurface3DGraph from "@/components/PnlSurface3DGraph";
import MultiPnlSurfaceGraph from "@/components/MultiPnlSurfaceGraph";
import DominanceSurfaceGraph from "@/components/DominanceSurfaceGraph";
import SmileGraph from "@/components/SmileGraph";
import { Loader2, BarChart2, Activity, ShieldAlert, LineChart as LineChartIcon, Layers, Box, Swords } from "lucide-react";

export default function Home() {
  const [ticker, setTicker] = useState("BTC");
  const [expirations, setExpirations] = useState<string[]>([]);
  const [selectedExpiry, setSelectedExpiry] = useState<string>("");
  
  const [loadingExpirations, setLoadingExpirations] = useState(false);
  const [loadingChain, setLoadingChain] = useState(false);
  
  const [chainData, setChainData] = useState<any>(null);
  const [optionType, setOptionType] = useState<"calls" | "puts">("calls");
  
  const [surfaceData, setSurfaceData] = useState<any>(null);
  const [smileData, setSmileData] = useState<any>(null);
  
  const [selectedStrikes, setSelectedStrikes] = useState<number[]>([]);
  const [multiDecayData, setMultiDecayData] = useState<any>(null);
  const [multiLoading, setMultiLoading] = useState(false);
  
  const [monteCarloData, setMonteCarloData] = useState<any>(null);
  const [mcLoading, setMcLoading] = useState(false);
  const [selectedOption, setSelectedOption] = useState<any>(null);
  const [pnlSurfaceData, setPnlSurfaceData] = useState<any>(null);
  const [multiSurfaceData, setMultiSurfaceData] = useState<any>(null);
  const [multiSurfaceLoading, setMultiSurfaceLoading] = useState(false);
  const [dominanceData, setDominanceData] = useState<any>(null);
  const [domLoading, setDomLoading] = useState(false);

  const API_URL = "http://localhost:8000/api";

  // Fetch expirations
  useEffect(() => {
    const fetchExps = async () => {
      setLoadingExpirations(true);
      try {
        const res = await axios.get(`${API_URL}/expirations?currency=${ticker}`);
        const exps = res.data.expirations || [];
        setExpirations(exps);
        if (exps.length > 0) {
          // Skip very near-term expiries (often empty). Pick index 2 or the last one if fewer exist.
          const idx = Math.min(2, exps.length - 1);
          setSelectedExpiry(exps[idx]);
        } else {
          setSelectedExpiry("");
        }
      } catch (e) {
        console.error(e);
      }
      setLoadingExpirations(false);
    };
    fetchExps();
  }, [ticker]);

  // Fetch chain data
  useEffect(() => {
    if (!selectedExpiry) return;
    
    const fetchChain = async () => {
      setLoadingChain(true);
      setChainData(null);
      setMonteCarloData(null);
      setSelectedOption(null);
      setSelectedStrikes([]);
      setMultiDecayData(null);
      try {
        const res = await axios.post(`${API_URL}/chain`, {
          ticker: ticker,
          expiry: selectedExpiry
        });
        setChainData(res.data);
      } catch (e) {
        console.error(e);
      }
      setLoadingChain(false);
    };
    fetchChain();
  }, [selectedExpiry, ticker]);

  // Fetch 3D Surface separately when optionType or expiry changes
  useEffect(() => {
    if (!selectedExpiry) return;
    const fetchSurface = async () => {
        try {
          const surfRes = await axios.post(`${API_URL}/surface`, {
            ticker: ticker,
            expiry: selectedExpiry,
            option_type: optionType.slice(0, -1)
          });
          setSurfaceData(surfRes.data);
        } catch (e) {
          console.error(e);
        }
    };
    fetchSurface();
  }, [selectedExpiry, ticker, optionType]);

  // Fetch the solved volatility smile (per-strike IV via Newton-Raphson/Brent)
  useEffect(() => {
    if (!selectedExpiry) return;
    const fetchSmile = async () => {
        try {
          const smileRes = await axios.post(`${API_URL}/smile`, {
            ticker: ticker,
            expiry: selectedExpiry,
            option_type: optionType.slice(0, -1)
          });
          setSmileData(smileRes.data);
        } catch (e) {
          console.error(e);
        }
    };
    fetchSmile();
  }, [selectedExpiry, ticker, optionType]);

  const toggleStrike = (strike: number) => {
    setSelectedStrikes(prev => prev.includes(strike) ? prev.filter(s => s !== strike) : [...prev, strike]);
  };

  const plotMultiDecay = async () => {
    if (selectedStrikes.length === 0) return;
    setMultiLoading(true);
    try {
      const res = await axios.post(`${API_URL}/multi-decay`, {
        ticker: ticker,
        strikes: selectedStrikes,
        expiry: selectedExpiry,
        option_type: optionType.slice(0, -1)
      });
      setMultiDecayData(res.data);
    } catch (e) {
      console.error(e);
    }
    setMultiLoading(false);
  };

  const plotMultiSurface = async () => {
    if (selectedStrikes.length === 0 || selectedStrikes.length > 5) return;
    setMultiSurfaceLoading(true);
    try {
      // Get the purchase prices for each selected strike from the chain data
      const purchasePrices = selectedStrikes.map(strike => {
        const opt = activeTableData?.find((o: any) => o.strike === strike);
        return opt ? (opt.ask || opt.bs_price) : 0;
      });
      const res = await axios.post(`${API_URL}/multi-pnl-surface`, {
        ticker: ticker,
        strikes: selectedStrikes,
        expiry: selectedExpiry,
        option_type: optionType.slice(0, -1),
        purchase_prices: purchasePrices
      });
      setMultiSurfaceData(res.data);
    } catch (e) {
      console.error(e);
    }
    setMultiSurfaceLoading(false);
  };

  const plotMonteCarlo = async (opt: any) => {
    setSelectedOption(opt);
    setMcLoading(true);
    setPnlSurfaceData(null);
    try {
      const [mcRes, pnlRes] = await Promise.all([
        axios.post(`${API_URL}/monte-carlo`, {
          ticker: ticker,
          strike: opt.strike,
          expiry: selectedExpiry,
          option_type: optionType.slice(0, -1),
          num_paths: 100,
          purchase_price: opt.ask || opt.bs_price,
          investment_amount: 5000
        }),
        axios.post(`${API_URL}/pnl-surface`, {
          ticker: ticker,
          strike: opt.strike,
          expiry: selectedExpiry,
          option_type: optionType.slice(0, -1),
          purchase_price: opt.ask || opt.bs_price
        })
      ]);
      setMonteCarloData(mcRes.data);
      setPnlSurfaceData(pnlRes.data);
    } catch (e) {
      console.error(e);
    }
    setMcLoading(false);
  };

  const plotDominance = async (opt: any) => {
    setSelectedOption(opt);
    setDomLoading(true);
    try {
      const res = await axios.post(`${API_URL}/dominance-surface`, {
        ticker: ticker,
        strike: opt.strike,
        expiry: selectedExpiry,
        option_type: optionType.slice(0, -1),
        purchase_price: opt.ask || opt.bs_price,
        investment_amount: 10000
      });
      setDominanceData(res.data);
    } catch (e) {
      console.error(e);
    }
    setDomLoading(false);
  };

  const activeTableData = chainData ? chainData[optionType] : [];

  return (
    <div className="min-h-screen bg-neutral-950 text-neutral-300 font-mono flex flex-col">
      {/* Top Navigation */}
      <div className="border-b border-neutral-800 p-4 bg-neutral-950 flex items-center justify-between">
        <h2 className="text-xl font-bold text-white tracking-tight flex items-center">
          <BarChart2 className="mr-2 h-5 w-5 text-blue-500" /> QUANT EDGE <span className="ml-3 text-xs text-neutral-500 font-normal uppercase tracking-widest hidden md:inline">Institutional Options Dashboard</span>
        </h2>
        
        <div className="flex items-center space-x-4">
          <div className="flex items-center">
            <span className="text-xs text-neutral-500 mr-2 uppercase hidden sm:inline">Asset</span>
            <select 
              className="bg-neutral-900 border border-neutral-700 text-white p-1.5 text-sm focus:outline-none"
              value={ticker}
              onChange={(e) => setTicker(e.target.value)}
            >
              <option value="BTC">BTC</option>
              <option value="ETH">ETH</option>
              <option value="SOL">SOL</option>
            </select>
          </div>

          <div className="flex items-center">
            <span className="text-xs text-neutral-500 mr-2 uppercase hidden sm:inline">Expiry</span>
            <select 
              className="bg-neutral-900 border border-neutral-700 text-white p-1.5 text-sm focus:outline-none disabled:opacity-50"
              value={selectedExpiry}
              onChange={(e) => setSelectedExpiry(e.target.value)}
              disabled={loadingExpirations || expirations.length === 0}
            >
              {expirations.map(exp => (
                <option key={exp} value={exp}>{exp}</option>
              ))}
            </select>
            {loadingExpirations && <Loader2 className="animate-spin h-4 w-4 ml-2 text-neutral-500" />}
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 p-6 overflow-y-auto">
        {loadingChain ? (
          <div className="flex flex-col items-center justify-center h-64 text-neutral-500">
            <Loader2 className="animate-spin h-8 w-8 mb-4 text-blue-500" />
            <p className="uppercase tracking-widest text-xs font-bold">Fetching live chain & computing Quant Models...</p>
          </div>
        ) : !chainData ? (
          <div className="flex flex-col items-center justify-center h-64 text-neutral-600">
            <ShieldAlert className="h-8 w-8 mb-4" />
            <p className="uppercase tracking-widest text-xs">Select an Expiry to view Data</p>
          </div>
        ) : (
          <div className="space-y-6">
            
            {/* Market Info Strip */}
            <div className="flex space-x-8 bg-neutral-900 border border-neutral-800 p-4">
              <div>
                <div className="text-xs text-neutral-500 uppercase tracking-wider mb-1">Underlying Price</div>
                <div className="text-xl font-bold text-white">${chainData.current_price?.toLocaleString()}</div>
              </div>
              <div>
                <div className="text-xs text-neutral-500 uppercase tracking-wider mb-1">Implied Vol (DVOL)</div>
                <div className="text-xl font-bold text-white">{(chainData.volatility * 100).toFixed(1)}%</div>
              </div>
              <div>
                <div className="text-xs text-neutral-500 uppercase tracking-wider mb-1">Risk-Free Rate</div>
                <div className="text-xl font-bold text-white">5.0%</div>
              </div>
            </div>

            {/* Graphs Row 1 */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
              <div className="h-80">
                <ExpandableGraphWrapper title="Theoretical vs Market">
                  <TheoreticalPriceGraph data={activeTableData} title={`${ticker} ${optionType.toUpperCase()}`} />
                </ExpandableGraphWrapper>
              </div>
              <div className="h-80">
                <ExpandableGraphWrapper title="Valuation">
                  <ValuationGraph data={activeTableData} title={`${ticker} ${optionType.toUpperCase()}`} />
                </ExpandableGraphWrapper>
              </div>
            </div>
            
            {/* Graphs Row 2 */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
              <div className="h-[500px]">
                <ExpandableGraphWrapper title="The Greeks">
                  <GreeksGraph data={activeTableData} title={`${ticker} ${optionType.toUpperCase()}`} />
                </ExpandableGraphWrapper>
              </div>
              <div className="h-[500px]">
                {surfaceData ? (
                  <ExpandableGraphWrapper title="3D Profit Surface">
                    <Surface3DGraph data={surfaceData} title={`${ticker} ${optionType.toUpperCase()} Profit Surface`} />
                  </ExpandableGraphWrapper>
                ) : (
                  <div className="flex items-center justify-center h-full bg-neutral-900 border border-neutral-800 text-neutral-600 rounded"><Loader2 className="animate-spin h-8 w-8" /></div>
                )}
              </div>
            </div>

            {/* Volatility Smile: solved per-strike IV vs the flat DVOL index */}
            <div className="h-80 mb-6">
              <ExpandableGraphWrapper title="Volatility Smile (Solved)">
                {smileData ? (
                  <SmileGraph data={smileData} title={`${ticker} ${optionType.toUpperCase()} Implied Vol Smile`} />
                ) : (
                  <div className="flex items-center justify-center h-full bg-neutral-900 border border-neutral-800 text-neutral-600"><Loader2 className="animate-spin h-8 w-8" /></div>
                )}
              </ExpandableGraphWrapper>
            </div>

            {/* Multi-Strike Decay Graph (If generated) */}
            {multiDecayData && (
              <div className="animate-in fade-in slide-in-from-bottom-4 duration-500 mb-6 h-[400px]">
                <ExpandableGraphWrapper title="Multi-Strike Decay">
                  <MultiStrikeDecayGraph 
                    data={multiDecayData} 
                    title={`Premium Time Decay for Selected Strikes`}
                  />
                </ExpandableGraphWrapper>
              </div>
            )}

            {/* Monte Carlo Graph (If generated) */}
            {monteCarloData && selectedOption && (
              <div className="animate-in fade-in slide-in-from-bottom-4 duration-500 mb-6 h-[400px]">
                <ExpandableGraphWrapper title="Monte Carlo Simulation">
                  <MonteCarloGraph 
                    data={monteCarloData} 
                    title={`100 GBM Monte Carlo Paths P&L: $${selectedOption.strike} ${optionType.slice(0,-1).toUpperCase()}`}
                  />
                </ExpandableGraphWrapper>
              </div>
            )}

            {pnlSurfaceData && selectedOption && (
              <div className="animate-in fade-in slide-in-from-bottom-4 duration-500 mb-6 h-[500px]">
                <ExpandableGraphWrapper title="P&L Surface (Underlying vs Time)">
                  <PnlSurface3DGraph 
                    data={pnlSurfaceData}
                    title={`P&L Surface: $${selectedOption.strike} ${optionType.slice(0,-1).toUpperCase()}`}
                  />
                </ExpandableGraphWrapper>
              </div>
            )}

            {/* Strategic Dominance: Options vs Spot+Staking */}
            {dominanceData && (
              <div className="animate-in fade-in slide-in-from-bottom-4 duration-500 mb-6 h-[600px]">
                <ExpandableGraphWrapper title="Strategy Dominance: Options vs Spot+Staking">
                  <DominanceSurfaceGraph 
                    data={dominanceData}
                    title={`Options vs Spot+Staking: $${dominanceData.strike?.toLocaleString()} ${optionType.slice(0,-1).toUpperCase()}`}
                  />
                </ExpandableGraphWrapper>
              </div>
            )}

            {/* Combined Multi-Strike P&L Surfaces */}
            {multiSurfaceData && (
              <div className="animate-in fade-in slide-in-from-bottom-4 duration-500 mb-6 h-[600px]">
                <ExpandableGraphWrapper title="Combined P&L Surfaces">
                  <MultiPnlSurfaceGraph 
                    data={multiSurfaceData}
                    title={`Combined P&L Surfaces: ${multiSurfaceData.surfaces?.map((s: any) => '$' + s.strike.toLocaleString()).join(' | ')}`}
                  />
                </ExpandableGraphWrapper>
              </div>
            )}

            {/* Data Table */}
            <div>
              <div className="flex justify-between items-end mb-2">
                <div className="flex space-x-4">
                  <h3 className="text-sm font-semibold text-neutral-400 uppercase tracking-widest flex items-center h-full">
                    <Activity className="h-4 w-4 mr-2" /> Live Option Chain
                  </h3>
                  <button 
                    onClick={plotMultiDecay}
                    disabled={selectedStrikes.length === 0 || multiLoading}
                    className="bg-blue-600 text-white font-bold text-xs px-3 py-1.5 flex items-center hover:bg-blue-500 disabled:opacity-50 transition-colors"
                  >
                    {multiLoading ? <Loader2 className="h-3 w-3 mr-2 animate-spin" /> : <Layers className="h-3 w-3 mr-2" />}
                    COMPARE DECAY ({selectedStrikes.length})
                  </button>
                  <button 
                    onClick={plotMultiSurface}
                    disabled={selectedStrikes.length === 0 || selectedStrikes.length > 5 || multiSurfaceLoading}
                    className="bg-purple-600 text-white font-bold text-xs px-3 py-1.5 flex items-center hover:bg-purple-500 disabled:opacity-50 transition-colors"
                  >
                    {multiSurfaceLoading ? <Loader2 className="h-3 w-3 mr-2 animate-spin" /> : <Box className="h-3 w-3 mr-2" />}
                    3D P&L SURFACES ({Math.min(selectedStrikes.length, 5)})
                  </button>
                </div>
                
                <div className="flex bg-neutral-900 border border-neutral-700">
                  <button 
                    onClick={() => { setOptionType("calls"); setSelectedStrikes([]); setMultiDecayData(null); }}
                    className={`px-4 py-1 text-xs font-bold uppercase transition-colors ${optionType === 'calls' ? 'bg-blue-600 text-white' : 'text-neutral-500 hover:bg-neutral-800'}`}
                  >
                    Calls
                  </button>
                  <button 
                    onClick={() => { setOptionType("puts"); setSelectedStrikes([]); setMultiDecayData(null); }}
                    className={`px-4 py-1 text-xs font-bold uppercase transition-colors ${optionType === 'puts' ? 'bg-red-600 text-white' : 'text-neutral-500 hover:bg-neutral-800'}`}
                  >
                    Puts
                  </button>
                </div>
              </div>
              
              <div className="overflow-x-auto border border-neutral-800 bg-neutral-900">
                <table className="w-full text-left text-xs whitespace-nowrap">
                  <thead className="bg-neutral-950 text-neutral-400 border-b border-neutral-800">
                    <tr>
                      <th className="p-3 w-8 text-center"><input type="checkbox" disabled className="bg-neutral-800" /></th>
                      <th className="p-3 font-semibold">Strike</th>
                      <th className="p-3 font-semibold text-right">Bid</th>
                      <th className="p-3 font-semibold text-right">Ask (Mkt)</th>
                      <th className="p-3 font-semibold text-right text-blue-400">BS Theoretical</th>
                      <th className="p-3 font-semibold text-right" title="Solved via Newton-Raphson/Brent from the quoted market price">IV (Solved)</th>
                      <th className="p-3 font-semibold text-right">Volume</th>
                      <th className="p-3 font-semibold text-right border-l border-neutral-800">Delta</th>
                      <th className="p-3 font-semibold text-right">Gamma</th>
                      <th className="p-3 font-semibold text-right">Theta</th>
                      <th className="p-3 font-semibold text-right">Vega</th>
                      <th className="p-3 font-semibold text-center border-l border-neutral-800" colSpan={2}>Simulate</th>
                    </tr>
                  </thead>
                  <tbody>
                    {activeTableData?.map((opt: any, idx: number) => {
                      const isITM = optionType === 'calls' ? opt.strike < chainData.current_price : opt.strike > chainData.current_price;
                      const isSelected = selectedStrikes.includes(opt.strike);
                      return (
                        <tr key={idx} className={`border-b border-neutral-800/50 hover:bg-neutral-800 transition-colors ${isITM ? 'bg-neutral-900/50' : ''}`}>
                          <td className="p-3 text-center">
                            <input 
                              type="checkbox" 
                              checked={isSelected}
                              onChange={() => toggleStrike(opt.strike)}
                              className="w-3 h-3 text-blue-600 bg-neutral-800 border-neutral-700"
                            />
                          </td>
                          <td className="p-3 font-bold text-white">${opt.strike.toLocaleString()}</td>
                          <td className="p-3 text-right">${opt.bid?.toFixed(2)}</td>
                          <td className="p-3 text-right text-white">${opt.ask?.toFixed(2)}</td>
                          <td className="p-3 text-right text-blue-400 font-bold">${opt.bs_price?.toFixed(2)}</td>
                          <td
                            className={`p-3 text-right ${opt.iv_source === 'solved_illiquid' ? 'text-orange-400' : ''}`}
                            title={
                              opt.iv_source === 'solved' ? 'Solved from a liquid market price' :
                              opt.iv_source === 'solved_illiquid' ? 'Solved, but strike has zero volume/OI -- quote may be stale, IV can be unreliable' :
                              opt.iv_source === 'deribit' ? 'Deribit-reported (solver could not converge)' :
                              'Flat DVOL fallback'
                            }
                          >
                            {(opt.iv_solved * 100).toFixed(1)}%
                            {opt.iv_source !== 'solved' && <span className="ml-1">{opt.iv_source === 'solved_illiquid' ? '⚠' : '*'}</span>}
                          </td>
                          <td className="p-3 text-right">{opt.volume}</td>
                          <td className="p-3 text-right border-l border-neutral-800">{opt.delta?.toFixed(4)}</td>
                          <td className="p-3 text-right">{opt.gamma?.toFixed(4)}</td>
                          <td className="p-3 text-right">{opt.theta?.toFixed(4)}</td>
                          <td className="p-3 text-right">{opt.vega?.toFixed(4)}</td>
                          <td className="p-3 text-center border-l border-neutral-800">
                            <div className="flex items-center justify-center space-x-1">
                              <button 
                                onClick={() => plotMonteCarlo(opt)}
                                disabled={mcLoading}
                                className="text-xs bg-neutral-800 border border-neutral-700 px-2 py-1 text-white hover:bg-neutral-700 transition-colors flex items-center"
                              >
                                {mcLoading && selectedOption?.strike === opt.strike ? <Loader2 className="h-3 w-3 animate-spin" /> : <LineChartIcon className="h-3 w-3 mr-1" />}
                                MC
                              </button>
                              <button 
                                onClick={() => plotDominance(opt)}
                                disabled={domLoading}
                                className="text-xs bg-purple-900/50 border border-purple-700/50 px-2 py-1 text-purple-300 hover:bg-purple-800/50 transition-colors flex items-center"
                              >
                                {domLoading && selectedOption?.strike === opt.strike ? <Loader2 className="h-3 w-3 animate-spin" /> : <Swords className="h-3 w-3 mr-1" />}
                                vs Spot
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                    {activeTableData?.length === 0 && (
                      <tr>
                        <td colSpan={12} className="p-6 text-center text-neutral-500">No data available for this chain.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>

          </div>
        )}
      </div>
    </div>
  );
}
