import { useState, useEffect } from 'react';
import { 
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, 
  Tooltip, ResponsiveContainer, Legend 
} from 'recharts';
import { Activity, Server, Zap, Cpu } from 'lucide-react';
import './index.css';

const COLORS = {
  kafka: '#3b82f6',
  rabbitmq: '#f97316'
};

const CustomTooltip = ({ active, payload, label, formatter }) => {
  if (active && payload && payload.length) {
    return (
      <div className="custom-tooltip">
        <p className="label">{label}</p>
        {payload.map((entry, index) => (
          <div key={index} className="tooltip-item" style={{ color: entry.color }}>
            <span style={{fontWeight: 'bold'}}>{entry.name === 'kafka' ? 'Kafka' : 'RabbitMQ'}:</span>
            <span>{formatter ? formatter(entry.value) : entry.value}</span>
          </div>
        ))}
      </div>
    );
  }
  return null;
};

function formatNumber(num) {
  if (num >= 1000000) return (num / 1000000).toFixed(2) + 'M';
  if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
  return num.toFixed(2);
}

function App() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    fetch('/data.json')
      .then(res => res.json())
      .then(json => {
        setData(json);
        setLoading(false);
      })
      .catch(err => {
        console.error("Error loading data:", err);
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div style={{ display: 'flex', height: '100vh', justifyContent: 'center', alignItems: 'center' }}>
        <div className="loading-spinner"></div>
        <h2 style={{marginLeft: '1rem'}}>Loading benchmark data...</h2>
      </div>
    );
  }

  if (!data) {
    return (
      <div style={{ display: 'flex', height: '100vh', justifyContent: 'center', alignItems: 'center' }}>
        <h2>Failed to load data. Ensure data.json exists in the public directory.</h2>
      </div>
    );
  }

  // --- Transform Data for Recharts ---
  const sizes = ['10b', '100b', '1kb', '10kb', '50kb', '100kb'];
  const sizeLabels = ['10 B', '100 B', '1 KB', '10 KB', '50 KB', '100 KB'];
  const throughputData = sizes.map((size, i) => {
    const k = data.throughput?.kafka?.find(d => d.msg_label === size)?.max_pub_rate || 0;
    const r = data.throughput?.rabbitmq?.find(d => d.msg_label === size)?.max_pub_rate || 0;
    return { name: sizeLabels[i], kafka: k, rabbitmq: r };
  });

  const loads = ['1 MBps', '3 MBps', '6 MBps', '10 MBps', '15 MBps'];
  const latencyData = loads.map(load => {
    const k = data.latency?.kafka?.find(d => d.load === load)?.lat_p99 || null;
    const r = data.latency?.rabbitmq?.find(d => d.load === load)?.lat_p99 || null;
    return { name: load, kafka: k, rabbitmq: r };
  });

  const topologies = ['1P1C', '2P2C', '4P4C', '8P8C'];
  const mpmcData = topologies.map(top => {
    const k = data.mpmc?.kafka?.find(d => d.topology === top)?.avg_pub_rate || 0;
    const r = data.mpmc?.rabbitmq?.find(d => d.topology === top)?.avg_pub_rate || 0;
    return { name: top, kafka: k, rabbitmq: r };
  });

  const threads = ['1T', '2T', '4T', '8T'];
  const coreData = threads.map(th => {
    const k = data.core_scaling?.kafka?.find(d => d.threads === th)?.avg_pub_rate || 0;
    const r = data.core_scaling?.rabbitmq?.find(d => d.threads === th)?.avg_pub_rate || 0;
    return { name: th, kafka: k, rabbitmq: r };
  });

  const tailData = loads.map(load => {
    const k999 = data.latency?.kafka?.find(d => d.load === load)?.lat_p999 || null;
    const r999 = data.latency?.rabbitmq?.find(d => d.load === load)?.lat_p999 || null;
    const k9999 = data.latency?.kafka?.find(d => d.load === load)?.lat_p9999 || null;
    const r9999 = data.latency?.rabbitmq?.find(d => d.load === load)?.lat_p9999 || null;
    return { name: load, kafka_p999: k999, rabbitmq_p999: r999, kafka_p9999: k9999, rabbitmq_p9999: r9999 };
  });

  const mpmcPerProducerData = topologies.map(top => {
    const p = parseInt(top.charAt(0));
    const k = (data.mpmc?.kafka?.find(d => d.topology === top)?.avg_pub_rate || 0) / p;
    const r = (data.mpmc?.rabbitmq?.find(d => d.topology === top)?.avg_pub_rate || 0) / p;
    return { name: top, kafka: k, rabbitmq: r };
  });

  const mpmcEfficiencyData = topologies.filter(t => t !== '1P1C').map(top => {
    const n = parseInt(top.charAt(0));
    const k1 = data.mpmc?.kafka?.find(d => d.topology === '1P1C')?.avg_pub_rate || 0;
    const r1 = data.mpmc?.rabbitmq?.find(d => d.topology === '1P1C')?.avg_pub_rate || 0;
    const kn = data.mpmc?.kafka?.find(d => d.topology === top)?.avg_pub_rate || 0;
    const rn = data.mpmc?.rabbitmq?.find(d => d.topology === top)?.avg_pub_rate || 0;
    return { 
      name: top, 
      kafka: k1 > 0 ? (kn / k1) / n : 0, 
      rabbitmq: r1 > 0 ? (rn / r1) / n : 0 
    };
  });

  const renderTabContent = () => {
    switch(activeTab) {
      case 'overview':
        return (
          <div className="dashboard-grid">
            <ChartCard title="Throughput Capacity" subtitle="Max events/s (SPSC)" icon={<Zap size={20} />} data={throughputData} type="bar" />
            <ChartCard title="End-to-End Latency" subtitle="P99 (ms) vs Load" icon={<Activity size={20} />} data={latencyData} type="line" logY />
            <ChartCard title="Topology Scaling" subtitle="MPMC events/s" icon={<Server size={20} />} data={mpmcData} type="bar" />
            <ChartCard title="Thread Scaling" subtitle="Throughput vs Workers" icon={<Cpu size={20} />} data={coreData} type="line" />
          </div>
        );
      case 'persistence':
        return (
          <div className="dashboard-grid">
            <StaticPlotCard title="Throughput Overhead" subtitle="No-Persist vs Persist (Log Scale)" image="/plots/persistence_throughput_mbps.png" />
            <StaticPlotCard title="Performance Drop" subtitle="Throughput reduction percentage" image="/plots/persistence_overhead.png" />
            <StaticPlotCard title="Throughput (Events/s)" subtitle="Message rate comparison" image="/plots/persistence_throughput_events.png" />
          </div>
        );
      case 'parameters':
        return (
          <div className="dashboard-grid">
            <StaticPlotCard title="Batch Size Heatmap" subtitle="Linger vs Batch Size Throughput" image="/plots/param_heatmap.png" fullWidth />
            <StaticPlotCard title="Linger.ms Impact" subtitle="Throughput Tradeoff" image="/plots/param_linger_throughput.png" />
            <StaticPlotCard title="Acks Reliability" subtitle="Performance cost of acks" image="/plots/param_acks_comparison.png" />
          </div>
        );
      case 'throughput':
        return (
          <div className="dashboard-grid">
            <ChartCard title="SPSC Throughput" subtitle="Raw events/sec" icon={<Zap size={20} />} data={throughputData} type="bar" />
            <ChartCard title="MPMC Throughput" subtitle="Total cluster capacity" icon={<Server size={20} />} data={mpmcData} type="bar" />
          </div>
        );
      case 'latency':
        return (
          <div className="dashboard-grid">
            <ChartCard title="Tail Latency (P99)" subtitle="ms (Log Scale)" icon={<Activity size={20} />} data={latencyData} type="line" logY />
            <ChartCard title="Extreme Tail (P99.9)" subtitle="ms (Log Scale)" icon={<Activity size={20} />} 
              data={tailData.map(d => ({name: d.name, kafka: d.kafka_p999, rabbitmq: d.rabbitmq_p999}))} type="line" logY />
            <ChartCard title="Extreme Tail (P99.99)" subtitle="ms (Log Scale)" icon={<Activity size={20} />} 
              data={tailData.map(d => ({name: d.name, kafka: d.kafka_p9999, rabbitmq: d.rabbitmq_p9999}))} type="line" logY />
          </div>
        );
      case 'scaling':
        return (
          <div className="dashboard-grid">
            <ChartCard title="MPMC Scaling" subtitle="Throughput by Topology" icon={<Server size={20} />} data={mpmcData} type="bar" />
            <ChartCard title="Per-Producer Rate" subtitle="Throughput per client" icon={<Zap size={20} />} data={mpmcPerProducerData} type="bar" />
            <ChartCard title="Scaling Efficiency" subtitle="Parallel efficiency (1.0 = perfect)" icon={<Zap size={20} />} data={mpmcEfficiencyData} type="line" />
            <ChartCard title="Core Scaling" subtitle="Throughput by Threads" icon={<Cpu size={20} />} data={coreData} type="line" />
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <div className="container">
      <header className="header">
        <div className="header-content">
          <h1>MQ Benchmark Dashboard</h1>
          <p>Comprehensive Performance Analysis: Kafka vs RabbitMQ</p>
        </div>
        <nav className="tabs">
          {['overview', 'persistence', 'parameters', 'throughput', 'latency', 'scaling'].map(tab => (
            <button 
              key={tab} 
              className={`tab-btn ${activeTab === tab ? 'active' : ''}`}
              onClick={() => setActiveTab(tab)}
            >
              {tab.charAt(0).toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </nav>
      </header>

      <main className="main-content">
        {renderTabContent()}
      </main>
      
      <footer className="footer">
        <p>Results measured on local hardware. Paper reference: Kafka 3.4.0 vs RabbitMQ 3.11.7.</p>
      </footer>
    </div>
  );
}

const ChartCard = ({ title, subtitle, icon, data, type, logY = false }) => (
  <div className="card">
    <div className="card-header">
      <div>
        <h2 className="card-title">{icon} {title}</h2>
        <p className="card-subtitle">{subtitle}</p>
      </div>
    </div>
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        {type === 'bar' ? (
          <BarChart data={data} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" vertical={false} />
            <XAxis dataKey="name" stroke="#a1a1aa" tickLine={false} axisLine={false} />
            <YAxis 
              stroke="#a1a1aa" tickLine={false} axisLine={false} 
              tickFormatter={(val) => formatNumber(val)}
            />
            <Tooltip content={<CustomTooltip />} cursor={{fill: 'rgba(255,255,255,0.05)'}} />
            <Legend />
            <Bar dataKey="kafka" name="Kafka" fill={COLORS.kafka} radius={[4, 4, 0, 0]} />
            <Bar dataKey="rabbitmq" name="RabbitMQ" fill={COLORS.rabbitmq} radius={[4, 4, 0, 0]} />
          </BarChart>
        ) : (
          <LineChart data={data} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" vertical={false} />
            <XAxis dataKey="name" stroke="#a1a1aa" tickLine={false} axisLine={false} />
            <YAxis 
              scale={logY ? "log" : "auto"} domain={['auto', 'auto']}
              stroke="#a1a1aa" tickLine={false} axisLine={false}
              tickFormatter={(val) => logY ? val + ' ms' : formatNumber(val)}
            />
            <Tooltip content={<CustomTooltip formatter={v => logY ? v + ' ms' : v.toLocaleString() + ' msg/s'} />} />
            <Legend />
            <Line type="monotone" dataKey="kafka" name="Kafka" stroke={COLORS.kafka} strokeWidth={3} dot={{ r: 4 }} activeDot={{ r: 6 }} />
            <Line type="monotone" dataKey="rabbitmq" name="RabbitMQ" stroke={COLORS.rabbitmq} strokeWidth={3} dot={{ r: 4 }} activeDot={{ r: 6 }} />
          </LineChart>
        )}
      </ResponsiveContainer>
    </div>
  </div>
);

const StaticPlotCard = ({ title, subtitle, image, fullWidth = false }) => (
  <div className={`card ${fullWidth ? 'full-width' : ''}`}>
    <div className="card-header">
      <div>
        <h2 className="card-title">{title}</h2>
        <p className="card-subtitle">{subtitle}</p>
      </div>
    </div>
    <div className="image-container">
      <img src={image} alt={title} style={{ width: '100%', borderRadius: '8px', border: '1px solid rgba(255,255,255,0.1)' }} />
    </div>
  </div>
);

export default App;
