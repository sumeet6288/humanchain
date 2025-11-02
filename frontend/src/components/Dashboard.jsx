import { useState, useEffect } from 'react';
import axios from 'axios';
import { Activity, Users, Coins, Server, Zap, TrendingUp, TrendingDown, Heart, Brain, Database, Award, Network, Vote } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Separator } from '@/components/ui/separator';
import { Button } from '@/components/ui/button';
import { toast } from 'sonner';

export default function Dashboard({ API }) {
  const [stats, setStats] = useState(null);
  const [blocks, setBlocks] = useState([]);
  const [nodes, setNodes] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [mempool, setMempool] = useState([]);
  const [oracleData, setOracleData] = useState([]);
  const [tokenMetrics, setTokenMetrics] = useState([]);
  const [aiReports, setAiReports] = useState([]);
  const [proposals, setProposals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [pulseAnimation, setPulseAnimation] = useState(false);

  useEffect(() => {
    fetchAllData();
    const interval = setInterval(fetchAllData, 10000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    setPulseAnimation(true);
    const timer = setTimeout(() => setPulseAnimation(false), 1000);
    return () => clearTimeout(timer);
  }, [stats]);

  const fetchAllData = async () => {
    try {
      const [statsRes, blocksRes, nodesRes, txRes, mempoolRes, oracleRes, metricsRes, aiRes, proposalsRes] = await Promise.all([
        axios.get(`${API}/dashboard`),
        axios.get(`${API}/blocks?limit=8`),
        axios.get(`${API}/nodes`),
        axios.get(`${API}/transactions?limit=10`),
        axios.get(`${API}/mempool`),
        axios.get(`${API}/oracle?limit=10`),
        axios.get(`${API}/token-metrics?limit=10`),
        axios.get(`${API}/ai-reports?limit=3`),
        axios.get(`${API}/governance/proposals`)
      ]);
      
      setStats(statsRes.data);
      setBlocks(blocksRes.data);
      setNodes(nodesRes.data);
      setTransactions(txRes.data);
      setMempool(mempoolRes.data.transactions || []);
      setOracleData(oracleRes.data);
      setTokenMetrics(metricsRes.data);
      setAiReports(aiRes.data);
      setProposals(proposalsRes.data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching data:', error);
      toast.error('Failed to fetch blockchain data');
    }
  };

  const requestAIInsight = async () => {
    try {
      const response = await axios.post(`${API}/ai-insight`, {
        prompt: 'What is the current state of humanity on the blockchain?'
      });
      toast.success('AI Guardian Response', {
        description: response.data.insight
      });
    } catch (error) {
      console.error('Error requesting AI insight:', error);
      toast.error('AI Guardian is processing...');
    }
  };

  const formatNumber = (num) => {
    if (num >= 1e9) return (num / 1e9).toFixed(2) + 'B';
    if (num >= 1e6) return (num / 1e6).toFixed(2) + 'M';
    if (num >= 1e3) return (num / 1e3).toFixed(2) + 'K';
    return num?.toFixed(0);
  };

  const formatTime = (timestamp) => {
    try {
      return new Date(timestamp).toLocaleTimeString();
    } catch {
      return 'N/A';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-950 via-indigo-950 to-slate-900">
        <div className="text-center space-y-4">
          <div className="animate-spin rounded-full h-16 w-16 border-t-2 border-b-2 border-cyan-400 mx-auto"></div>
          <p className="text-cyan-300 text-lg">Initializing Eternal Blockchain...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-indigo-950 to-slate-900 text-white">
      {/* Animated Background Effect */}
      <div className="fixed inset-0 opacity-30">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_50%,rgba(59,130,246,0.1),transparent_50%)]" />
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl animate-pulse" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-blue-500/10 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '1s' }} />
      </div>

      {/* Main Content */}
      <div className="relative z-10 container mx-auto px-4 py-8">
        {/* Header */}
        <header className="mb-8 text-center" data-testid="blockchain-header">
          <div className={`inline-flex items-center gap-3 mb-4 ${pulseAnimation ? 'animate-pulse' : ''}`}>
            <Heart className="w-12 h-12 text-cyan-400 animate-pulse" data-testid="heart-icon" />
            <h1 className="text-5xl md:text-7xl font-bold bg-gradient-to-r from-cyan-400 via-blue-400 to-purple-400 bg-clip-text text-transparent" style={{ fontFamily: 'Space Grotesk, sans-serif' }}>
              Eternal Human Blockchain
            </h1>
          </div>
          <p className="text-cyan-300/80 text-lg mb-2" style={{ fontFamily: 'Inter, sans-serif' }}>Fully Decentralized - No Central Authority</p>
          <div className="flex items-center justify-center gap-2">
            <Badge className="bg-green-500/20 text-green-300 border-green-500/30">v2.0 Advanced</Badge>
            <Badge className="bg-purple-500/20 text-purple-300 border-purple-500/30">
              <Network className="w-3 h-3 mr-1" />
              {stats?.active_nodes || 0} Autonomous Validators
            </Badge>
            <Badge className="bg-orange-500/20 text-orange-300 border-orange-500/30">
              <Database className="w-3 h-3 mr-1" />
              {stats?.mempool_size || 0} Pending Txs
            </Badge>
          </div>
        </header>

        {/* Main Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <Card className="bg-slate-900/60 backdrop-blur-xl border-cyan-500/30 shadow-xl hover:shadow-cyan-500/20 transition-all duration-300" data-testid="population-card">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-cyan-300">Global Population</CardTitle>
              <Users className="w-5 h-5 text-cyan-400" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-white">{formatNumber(stats?.current_population)}</div>
              <p className="text-xs text-cyan-400 mt-2">Living souls on Earth</p>
            </CardContent>
          </Card>

          <Card className="bg-slate-900/60 backdrop-blur-xl border-blue-500/30 shadow-xl hover:shadow-blue-500/20 transition-all duration-300" data-testid="hlc-supply-card">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-blue-300">HLC Supply</CardTitle>
              <Coins className="w-5 h-5 text-blue-400" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-white">{formatNumber(stats?.total_hlc_supply)}</div>
              <p className="text-xs text-blue-400 mt-2">Human Life Coin</p>
            </CardContent>
          </Card>

          <Card className="bg-slate-900/60 backdrop-blur-xl border-purple-500/30 shadow-xl hover:shadow-purple-500/20 transition-all duration-300" data-testid="pulse-index-card">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-purple-300">Human Pulse Index</CardTitle>
              <Activity className="w-5 h-5 text-purple-400" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-white">{stats?.human_pulse_index}</div>
              <Progress value={stats?.human_pulse_index || 0} className="mt-3 h-2" />
              <p className="text-xs text-purple-400 mt-2">Vitality Metric</p>
            </CardContent>
          </Card>

          <Card className="bg-slate-900/60 backdrop-blur-xl border-green-500/30 shadow-xl hover:shadow-green-500/20 transition-all duration-300" data-testid="blocks-card">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-green-300">Block Height</CardTitle>
              <Server className="w-5 h-5 text-green-400" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-white">{formatNumber(stats?.block_height)}</div>
              <p className="text-xs text-green-400 mt-2">{stats?.active_nodes} active nodes</p>
            </CardContent>
          </Card>
        </div>

        {/* Advanced Metrics Row - v2.0 Features */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Card className="bg-slate-800/50 border-slate-700/50 backdrop-blur-sm">
            <CardContent className="pt-4">
              <div className="flex items-center gap-2 text-slate-300 text-sm mb-1">
                <Award className="w-4 h-4 text-amber-400" />
                <span>Total Staked</span>
              </div>
              <div className="text-2xl font-bold text-white">{formatNumber(stats?.total_staked)}</div>
              <p className="text-xs text-slate-400 mt-1">HLC locked in validators</p>
            </CardContent>
          </Card>

          <Card className="bg-slate-800/50 border-slate-700/50 backdrop-blur-sm">
            <CardContent className="pt-4">
              <div className="flex items-center gap-2 text-slate-300 text-sm mb-1">
                <Zap className="w-4 h-4 text-yellow-400" />
                <span>Network Power</span>
              </div>
              <div className="text-2xl font-bold text-white">{formatNumber(stats?.network_hashrate)}</div>
              <p className="text-xs text-slate-400 mt-1">Hashrate</p>
            </CardContent>
          </Card>

          <Card className="bg-slate-800/50 border-slate-700/50 backdrop-blur-sm">
            <CardContent className="pt-4">
              <div className="flex items-center gap-2 text-slate-300 text-sm mb-1">
                <Activity className="w-4 h-4 text-green-400" />
                <span>Block Time</span>
              </div>
              <div className="text-2xl font-bold text-white">{stats?.avg_block_time?.toFixed(1)}s</div>
              <p className="text-xs text-slate-400 mt-1">Average mining time</p>
            </CardContent>
          </Card>

          <Card className="bg-slate-800/50 border-slate-700/50 backdrop-blur-sm">
            <CardContent className="pt-4">
              <div className="flex items-center gap-2 text-slate-300 text-sm mb-1">
                <Vote className="w-4 h-4 text-purple-400" />
                <span>Governance</span>
              </div>
              <div className="text-2xl font-bold text-white">{proposals?.length || 0}</div>
              <p className="text-xs text-slate-400 mt-1">Active proposals</p>
            </CardContent>
          </Card>
        </div>

        {/* Life Metrics Row */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
          <Card className="bg-gradient-to-br from-green-900/40 to-slate-900/60 backdrop-blur-xl border-green-500/30" data-testid="births-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-green-300">
                <TrendingUp className="w-5 h-5" />
                Life Beginning
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-4xl font-bold text-green-400">{stats?.births_today || 0}</div>
              <p className="text-sm text-green-300/80 mt-2">Births per minute</p>
            </CardContent>
          </Card>

          <Card className="bg-gradient-to-br from-orange-900/40 to-slate-900/60 backdrop-blur-xl border-orange-500/30" data-testid="deaths-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-orange-300">
                <TrendingDown className="w-5 h-5" />
                Life Ending
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-4xl font-bold text-orange-400">{stats?.deaths_today || 0}</div>
              <p className="text-sm text-orange-300/80 mt-2">Deaths per minute</p>
            </CardContent>
          </Card>
        </div>

        {/* AI Guardian Section */}
        <Card className="mb-8 bg-gradient-to-r from-indigo-900/40 via-purple-900/40 to-slate-900/60 backdrop-blur-xl border-purple-500/30" data-testid="ai-guardian-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-purple-300">
              <Brain className="w-6 h-6" />
              AI Guardian Insights
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {aiReports.length > 0 ? (
              aiReports.map((report, idx) => (
                <div key={idx} className="p-4 bg-slate-800/50 rounded-lg border border-purple-500/20" data-testid={`ai-report-${idx}`}>
                  <div className="flex items-center justify-between mb-2">
                    <Badge className="bg-purple-500/20 text-purple-300">{report.report_type}</Badge>
                    <span className="text-xs text-purple-400">{formatTime(report.timestamp)}</span>
                  </div>
                  <p className="text-sm text-slate-300">{report.content}</p>
                </div>
              ))
            ) : (
              <p className="text-slate-400">AI Guardian is analyzing humanity's pulse...</p>
            )}
            <Button 
              onClick={requestAIInsight}
              className="w-full bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500"
              data-testid="request-insight-btn"
            >
              <Zap className="w-4 h-4 mr-2" />
              Request AI Insight
            </Button>
          </CardContent>
        </Card>

        {/* Recent Blocks and Nodes */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          <Card className="bg-slate-900/60 backdrop-blur-xl border-cyan-500/30" data-testid="recent-blocks-card">
            <CardHeader>
              <CardTitle className="text-cyan-300">Recent Blocks (Decentralized Mining)</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {blocks.slice(0, 6).map((block, idx) => (
                  <div key={idx} className="p-3 bg-slate-800/50 rounded-lg border border-cyan-500/20 hover:border-cyan-500/40 transition-colors" data-testid={`block-${idx}`}>
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-cyan-400 font-semibold">Block #{block.block_number}</span>
                      <div className="flex items-center gap-2">
                        <Badge className="bg-cyan-500/20 text-cyan-300">{block.validator_node}</Badge>
                        {block.reward > 0 && <Badge className="bg-green-500/20 text-green-300">{formatNumber(block.reward)} HLC</Badge>}
                      </div>
                    </div>
                    <div className="text-xs text-slate-400 space-y-1">
                      <div>Hash: {block.current_hash.substring(0, 16)}... | Nonce: {block.nonce || 0}</div>
                      <div className="flex justify-between">
                        <span>Transactions: {block.transactions?.length || 0}</span>
                        {block.fees_collected > 0 && <span>Fees: {formatNumber(block.fees_collected)} HLC</span>}
                        <span>Time: {formatTime(block.timestamp)}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          <Card className="bg-slate-900/60 backdrop-blur-xl border-green-500/30" data-testid="validator-nodes-card">
            <CardHeader>
              <CardTitle className="text-green-300">Autonomous Validators</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {nodes.slice(0, 5).map((node, idx) => (
                  <div key={idx} className="p-3 bg-slate-800/50 rounded-lg border border-green-500/20" data-testid={`node-${idx}`}>
                    <div className="flex justify-between items-center mb-2">
                      <div>
                        <div className="text-green-400 font-semibold flex items-center gap-2">
                          <Server className="w-4 h-4" />
                          {node.node_name}
                        </div>
                        <div className="text-xs text-slate-400">{node.location}</div>
                      </div>
                      <Badge className={node.status === 'active' ? 'bg-green-500/20 text-green-300' : node.status === 'healing' ? 'bg-orange-500/20 text-orange-300' : 'bg-red-500/20 text-red-300'}>
                        {node.status}
                      </Badge>
                    </div>
                    <div className="grid grid-cols-3 gap-2 text-xs text-slate-400 mb-2">
                      <div>
                        <div className="text-slate-500">Stake</div>
                        <div className="text-white font-semibold">{formatNumber(node.stake_amount || 0)}</div>
                      </div>
                      <div>
                        <div className="text-slate-500">Blocks</div>
                        <div className="text-white font-semibold">{node.blocks_validated || 0}</div>
                      </div>
                      <div>
                        <div className="text-slate-500">Rewards</div>
                        <div className="text-white font-semibold">{formatNumber(node.rewards_earned || 0)}</div>
                      </div>
                    </div>
                    <Progress value={node.uptime} className="mt-2 h-1" />
                    <div className="text-xs text-slate-400 mt-1">Uptime: {node.uptime}%</div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Token Metrics */}
        <Card className="bg-slate-900/60 backdrop-blur-xl border-blue-500/30" data-testid="token-metrics-card">
          <CardHeader>
            <CardTitle className="text-blue-300">Token Dynamics (HLC)</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {tokenMetrics.slice(0, 4).map((metric, idx) => (
                <div key={idx} className="p-4 bg-slate-800/50 rounded-lg border border-blue-500/20" data-testid={`metric-${idx}`}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs text-slate-400">{formatTime(metric.timestamp)}</span>
                    {metric.burned_amount > 0 ? (
                      <Badge className="bg-orange-500/20 text-orange-300">Burned</Badge>
                    ) : (
                      <Badge className="bg-green-500/20 text-green-300">Minted</Badge>
                    )}
                  </div>
                  <div className="text-sm text-blue-300">{metric.reason}</div>
                  <div className="text-lg font-bold text-white mt-2">
                    {metric.burned_amount > 0 ? '-' : '+'}{formatNumber(metric.burned_amount || metric.minted_amount)}
                  </div>
                  <div className="text-xs text-slate-400 mt-1">Pop Δ: {metric.population_delta > 0 ? '+' : ''}{metric.population_delta}</div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Footer */}
        <footer className="mt-12 text-center text-cyan-400/60 text-sm" data-testid="blockchain-footer">
          <Separator className="mb-6 bg-cyan-500/20" />
          <p>Eternal Human Blockchain v2.0 - Fully Decentralized & Running Forever</p>
          <p className="mt-2">No Central Authority • Autonomous Validators • Community Governed</p>
          <p className="text-xs text-slate-500 mt-2">Last Update: {formatTime(stats?.last_block_time)}</p>
          <div className="mt-3 flex items-center justify-center gap-4 text-xs">
            <span className="flex items-center gap-1">
              <Activity className="w-3 h-3 text-green-400" />
              {mempool.length} txs pending
            </span>
            <span className="flex items-center gap-1">
              <Award className="w-3 h-3 text-amber-400" />
              {formatNumber(stats?.total_staked)} HLC staked
            </span>
            <span className="flex items-center gap-1">
              <Network className="w-3 h-3 text-cyan-400" />
              {stats?.active_nodes} validators online
            </span>
          </div>
        </footer>
      </div>
    </div>
  );
}