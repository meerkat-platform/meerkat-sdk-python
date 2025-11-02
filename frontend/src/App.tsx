import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Dashboard } from './pages/Dashboard';
import { TraceList } from './pages/TraceList';
import { TraceDetail } from './pages/TraceDetail';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/traces" element={<TraceList />} />
        <Route path="/traces/:traceId" element={<TraceDetail />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
