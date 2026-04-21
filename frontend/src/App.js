import React, { useState, useEffect } from 'react';
import './App.css';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function App() {
  const [counties, setCounties] = useState([]);
  const [selectedCounty, setSelectedCounty] = useState('');
  const [currentSearch, setCurrentSearch] = useState(null);
  const [searchStatus, setSearchStatus] = useState(null);
  const [results, setResults] = useState(null);
  const [history, setHistory] = useState([]);
  const [view, setView] = useState('home'); // 'home', 'progress', 'results'
  const [error, setError] = useState(null);

  // Fetch counties on mount
  useEffect(() => {
    fetch(`${API_URL}/api/counties`)
      .then(res => res.json())
      .then(data => setCounties(data.counties))
      .catch(err => setError('Failed to load counties'));
    
    fetchHistory();
  }, []);

  // Poll for status when search is running
  useEffect(() => {
    let interval;
    if (currentSearch && searchStatus?.status !== 'complete' && searchStatus?.status !== 'failed') {
      interval = setInterval(() => {
        fetch(`${API_URL}/api/search/${currentSearch}/status`)
          .then(res => res.json())
          .then(data => {
            setSearchStatus(data);
            if (data.status === 'complete') {
              fetchResults(currentSearch);
              fetchHistory();
            } else if (data.status === 'failed') {
              setError(data.error_message || 'Search failed');
              setView('home');
            }
          })
          .catch(err => console.error('Status poll error:', err));
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [currentSearch, searchStatus]);

  const fetchHistory = () => {
    fetch(`${API_URL}/api/history`)
      .then(res => res.json())
      .then(data => setHistory(data.searches))
      .catch(err => console.error('History fetch error:', err));
  };

  const fetchResults = (searchId) => {
    fetch(`${API_URL}/api/search/${searchId}/results`)
      .then(res => res.json())
      .then(data => {
        setResults(data);
        setView('results');
      })
      .catch(err => setError('Failed to load results'));
  };

  const startSearch = () => {
    if (!selectedCounty) return;
    
    setError(null);
    setView('progress');
    setSearchStatus({ status: 'starting', progress: 0, progress_message: 'Initiating search...' });
    
    fetch(`${API_URL}/api/search`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ county: selectedCounty })
    })
      .then(res => res.json())
      .then(data => {
        setCurrentSearch(data.search_id);
        if (data.status === 'complete') {
          fetchResults(data.search_id);
        } else {
          setSearchStatus({ status: data.status, progress: 5, progress_message: data.message });
        }
      })
      .catch(err => {
        setError('Failed to start search');
        setView('home');
      });
  };

  const viewPastSearch = (searchId) => {
    setCurrentSearch(searchId);
    fetchResults(searchId);
  };

  const exportToExcel = (searchId, lotId = null) => {
    const url = lotId 
      ? `${API_URL}/api/search/${searchId}/export?lot_id=${lotId}`
      : `${API_URL}/api/search/${searchId}/export`;
    window.open(url, '_blank');
  };

  const formatCurrency = (value) => {
    if (!value) return '-';
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(value);
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return '-';
    return new Date(dateStr).toLocaleDateString();
  };

  // HOME VIEW
  if (view === 'home') {
    return (
      <div className="app">
        <header className="header">
          <h1>🏠 Florida Lot Analyzer</h1>
          <p>Find vacant lots and comparable sales for underwriting</p>
        </header>

        <main className="main">
          <div className="search-section">
            <h2>New Search</h2>
            <div className="search-form">
              <select 
                value={selectedCounty} 
                onChange={(e) => setSelectedCounty(e.target.value)}
                className="county-select"
              >
                <option value="">Select a Florida County...</option>
                {counties.map(county => (
                  <option key={county} value={county}>{county} County</option>
                ))}
              </select>
              <button 
                onClick={startSearch} 
                disabled={!selectedCounty}
                className="search-button"
              >
                Search
              </button>
            </div>
            {error && <p className="error">{error}</p>}
          </div>

          <div className="history-section">
            <h2>Recent Searches</h2>
            {history.length === 0 ? (
              <p className="no-history">No previous searches</p>
            ) : (
              <div className="history-list">
                {history.map(search => (
                  <div key={search.id} className="history-item" onClick={() => viewPastSearch(search.id)}>
                    <div className="history-county">{search.county} County</div>
                    <div className="history-meta">
                      <span className={`status-badge ${search.status}`}>{search.status}</span>
                      <span>{search.lots_found || 0} lots</span>
                      <span>{formatDate(search.created_at)}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </main>
      </div>
    );
  }

  // PROGRESS VIEW
  if (view === 'progress') {
    return (
      <div className="app">
        <header className="header">
          <h1>🏠 Florida Lot Analyzer</h1>
        </header>

        <main className="main">
          <div className="progress-section">
            <h2>Searching {selectedCounty} County...</h2>
            
            <div className="progress-container">
              <div className="progress-bar">
                <div 
                  className="progress-fill" 
                  style={{ width: `${searchStatus?.progress || 0}%` }}
                />
              </div>
              <div className="progress-text">
                {searchStatus?.progress || 0}%
              </div>
            </div>
            
            <p className="progress-message">{searchStatus?.progress_message || 'Starting...'}</p>
            
            <p className="progress-note">
              This may take a few minutes. Please don't close this page.
            </p>
            
            <button onClick={() => { setView('home'); setCurrentSearch(null); }} className="cancel-button">
              Cancel
            </button>
          </div>
        </main>
      </div>
    );
  }

  // RESULTS VIEW
  if (view === 'results' && results) {
    return (
      <div className="app">
        <header className="header">
          <h1>🏠 Florida Lot Analyzer</h1>
          <button onClick={() => setView('home')} className="back-button">← Back to Search</button>
        </header>

        <main className="main results-main">
          <div className="results-header">
            <div>
              <h2>{results.search?.county} County Results</h2>
              <p className="results-meta">
                {results.lots?.length || 0} lots found • {formatDate(results.search?.created_at)}
              </p>
            </div>
            <button 
              onClick={() => exportToExcel(currentSearch)} 
              className="export-button"
            >
              📥 Export All to Excel
            </button>
          </div>

          {results.lots?.length === 0 ? (
            <div className="no-results">
              <p>No vacant lots found matching criteria (no HOA).</p>
              <p>Try a different county.</p>
            </div>
          ) : (
            <div className="lots-grid">
              {results.lots?.map(lot => (
                <LotCard 
                  key={lot.id} 
                  lot={lot} 
                  onExport={() => exportToExcel(currentSearch, lot.id)}
                  formatCurrency={formatCurrency}
                />
              ))}
            </div>
          )}
        </main>
      </div>
    );
  }

  return null;
}

function LotCard({ lot, onExport, formatCurrency }) {
  const [expanded, setExpanded] = useState(false);
  
  const avgCompPrice = lot.comps?.length > 0 
    ? lot.comps.reduce((sum, c) => sum + (c.sale_price || 0), 0) / lot.comps.length 
    : 0;
  
  const avgPricePerSqft = lot.comps?.length > 0
    ? lot.comps.reduce((sum, c) => sum + (c.price_per_sqft || 0), 0) / lot.comps.length
    : 0;

  return (
    <div className="lot-card">
      <div className="lot-header" onClick={() => setExpanded(!expanded)}>
        <div className="lot-address">
          <h3>{lot.address || 'Unknown Address'}</h3>
          <span className="lot-city">{lot.city}</span>
        </div>
        <div className="lot-price">
          {formatCurrency(lot.price)}
        </div>
      </div>
      
      <div className="lot-details">
        <div className="detail-item">
          <span className="label">Lot Size</span>
          <span className="value">
            {lot.lot_acres ? `${lot.lot_acres.toFixed(2)} acres` : lot.lot_sqft ? `${lot.lot_sqft.toLocaleString()} sqft` : '-'}
          </span>
        </div>
        <div className="detail-item">
          <span className="label">HOA</span>
          <span className="value hoa-none">{lot.hoa_status || 'None'}</span>
        </div>
        <div className="detail-item">
          <span className="label">Comps Found</span>
          <span className="value">{lot.comps?.length || 0}</span>
        </div>
        <div className="detail-item">
          <span className="label">Avg Comp Price</span>
          <span className="value">{formatCurrency(avgCompPrice)}</span>
        </div>
      </div>

      {lot.comps?.length > 0 && (
        <div className={`comps-section ${expanded ? 'expanded' : ''}`}>
          <div className="comps-header" onClick={() => setExpanded(!expanded)}>
            <span>Comparable Sales ({lot.comps.length})</span>
            <span className="expand-icon">{expanded ? '▼' : '▶'}</span>
          </div>
          
          {expanded && (
            <div className="comps-list">
              {lot.comps.map((comp, i) => (
                <div key={comp.id || i} className="comp-item">
                  <div className="comp-address">{comp.address}</div>
                  <div className="comp-details">
                    <span>{formatCurrency(comp.sale_price)}</span>
                    <span>{comp.home_sqft ? `${comp.home_sqft.toLocaleString()} sqft` : '-'}</span>
                    <span>{comp.bedrooms || '-'} bd / {comp.bathrooms || '-'} ba</span>
                    <span>{comp.distance_miles?.toFixed(1)} mi away</span>
                  </div>
                  {comp.price_per_sqft && (
                    <div className="comp-ppsf">${comp.price_per_sqft.toFixed(0)}/sqft</div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="lot-actions">
        <a href={lot.zillow_url} target="_blank" rel="noopener noreferrer" className="zillow-link">
          View on Zillow
        </a>
        <button onClick={onExport} className="export-lot-button">
          Export This Lot
        </button>
      </div>
    </div>
  );
}

export default App;
