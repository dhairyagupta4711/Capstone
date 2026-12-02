import React, { useState, useEffect } from 'react';
import {
  Activity, Users, UserPlus, UploadCloud, Database, LogOut,
  Search, Shield, CheckCircle, AlertTriangle, Clock, RefreshCw,
  FileText, Calendar, Pill, HeartPulse, ChevronRight, Stethoscope,
  ExternalLink, Key, UserCheck, BarChart3, AlertCircle
} from 'lucide-react';

const API_BASE = '/api';

export default function App() {
  // Authentication State
  const [token, setToken] = useState(localStorage.getItem('h360_token') || '');
  const [user, setUser] = useState(JSON.parse(localStorage.getItem('h360_user') || 'null'));
  const [loginForm, setLoginForm] = useState({ username: 'dr.smith', password: 'Doctor@Health360' });
  const [authError, setAuthError] = useState('');
  const [authLoading, setAuthLoading] = useState(false);

  // Active Navigation Tab
  const [activeTab, setActiveTab] = useState('patients');

  // Clinical & Patient Data State
  const [patients, setPatients] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedPatientId, setSelectedPatientId] = useState(null);
  const [patientDetail, setPatientDetail] = useState(null);
  const [loadingPatients, setLoadingPatients] = useState(false);
  const [inspectModalOpen, setInspectModalOpen] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);

  // New Patient Form State (Supports Partial / Null Data)
  const [newPatient, setNewPatient] = useState({
    patient_id: '',
    first_name: '',
    last_name: '',
    date_of_birth: '1985-06-15',
    gender: 'Female',
    contact_number: '',
    email: '',
    address: '',
    city: 'Springfield',
    postal_code: '',
    blood_group: 'O+',
    auto_generate_auth: true
  });
  const [formMsg, setFormMsg] = useState(null);
  const [generatedCreds, setGeneratedCreds] = useState(null);

  // CSV Upload State
  const [uploadTable, setUploadTable] = useState('patients');
  const [uploadFile, setUploadFile] = useState(null);
  const [uploadMsg, setUploadMsg] = useState(null);
  const [uploadLoading, setUploadLoading] = useState(false);

  // Pipeline Status State
  const [pipelineStatus, setPipelineStatus] = useState({ status: 'idle', recent_logs: '' });
  const [refreshingPipeline, setRefreshingPipeline] = useState(false);

  // Auto-fetch profile and initial data on login
  useEffect(() => {
    if (token) {
      fetchCurrentUser();
      pollPipelineStatus();
    }
  }, [token]);

  useEffect(() => {
    if (user) {
      if (user.role === 'patient') {
        setActiveTab('my-record');
        fetchPatientDeepDive(user.patient_id || 'PAT_00001');
      } else {
        fetchPatientsList();
      }
    }
  }, [user]);

  // Periodic pipeline polling
  useEffect(() => {
    const interval = setInterval(pollPipelineStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchCurrentUser = async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setUser(data);
        localStorage.setItem('h360_user', JSON.stringify(data));
      } else {
        handleLogout();
      }
    } catch {
      // Offline fallback
    }
  };

  const handleLogin = async (e) => {
    if (e) e.preventDefault();
    setAuthLoading(true);
    setAuthError('');
    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(loginForm)
      });
      const data = await res.json();
      if (res.ok) {
        setToken(data.access_token);
        setUser(data);
        localStorage.setItem('h360_token', data.access_token);
        localStorage.setItem('h360_user', JSON.stringify(data));
      } else {
        setAuthError(data.detail || 'Authentication failed. Please verify credentials.');
      }
    } catch (err) {
      setAuthError('Connection error. Ensure FastAPI backend is running on port 8000.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    setToken('');
    setUser(null);
    localStorage.removeItem('h360_token');
    localStorage.removeItem('h360_user');
  };

  const fetchPatientsList = async (search = '') => {
    setLoadingPatients(true);
    try {
      const url = search ? `${API_BASE}/patients?search=${encodeURIComponent(search)}` : `${API_BASE}/patients`;
      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setPatients(data.patients || []);
        setCurrentPage(1);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingPatients(false);
    }
  };

  const fetchPatientDeepDive = async (patientId) => {
    try {
      const res = await fetch(`${API_BASE}/patients/${patientId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setPatientDetail(data);
        setSelectedPatientId(patientId);
        setInspectModalOpen(true);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleCreatePatient = async (e) => {
    e.preventDefault();
    setFormMsg(null);
    setGeneratedCreds(null);
    try {
      const res = await fetch(`${API_BASE}/patients`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify(newPatient)
      });
      const data = await res.json();
      if (res.ok) {
        setFormMsg({ type: 'success', text: `Patient created with ID: ${data.patient_id}. dbt build triggered in background.` });
        if (data.credentials) {
          setGeneratedCreds(data.credentials);
        }
        setNewPatient({
          patient_id: '',
          first_name: '',
          last_name: '',
          date_of_birth: '1985-06-15',
          gender: 'Female',
          contact_number: '',
          email: '',
          address: '',
          city: 'Springfield',
          postal_code: '',
          blood_group: 'O+',
          auto_generate_auth: true
        });
        fetchPatientsList();
        pollPipelineStatus();
      } else {
        setFormMsg({ type: 'error', text: data.detail || 'Failed to create patient.' });
      }
    } catch (err) {
      setFormMsg({ type: 'error', text: 'Error connecting to server.' });
    }
  };

  const handleUploadCSV = async (e) => {
    e.preventDefault();
    if (!uploadFile) return;
    setUploadLoading(true);
    setUploadMsg(null);
    const formData = new FormData();
    formData.append('table_type', uploadTable);
    formData.append('file', uploadFile);

    try {
      const res = await fetch(`${API_BASE}/upload-csv`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: formData
      });
      const data = await res.json();
      if (res.ok) {
        setUploadMsg({ type: 'success', text: data.message });
        setUploadFile(null);
        fetchPatientsList();
        pollPipelineStatus();
      } else {
        setUploadMsg({ type: 'error', text: data.detail || 'Upload failed.' });
      }
    } catch (err) {
      setUploadMsg({ type: 'error', text: 'Connection failed.' });
    } finally {
      setUploadLoading(false);
    }
  };

  const pollPipelineStatus = async () => {
    try {
      const res = await fetch(`${API_BASE}/pipeline/status`);
      if (res.ok) {
        const data = await res.json();
        setPipelineStatus(data);
      }
    } catch {}
  };

  const handleTriggerDbtManual = async () => {
    setRefreshingPipeline(true);
    try {
      await fetch(`${API_BASE}/pipeline/trigger-dbt`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` }
      });
      pollPipelineStatus();
    } finally {
      setRefreshingPipeline(false);
    }
  };

  // Helper for quick prefilled demo logins
  const setDemoLogin = (role) => {
    if (role === 'doctor') setLoginForm({ username: 'dr.smith', password: 'Doctor@Health360' });
    if (role === 'nurse') setLoginForm({ username: 'nurse.sarah', password: 'Nurse@Health360' });
    if (role === 'patient') setLoginForm({ username: 'pat.john', password: 'Patient@Health360' });
  };

  // ---------------------------------------------------------------------------
  // 1. LOGIN SCREEN
  // ---------------------------------------------------------------------------
  if (!token || !user) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900 flex items-center justify-center p-4">
        <div className="max-w-md w-full bg-white rounded-2xl shadow-2xl p-8 border border-slate-100">
          <div className="text-center mb-6">
            <div className="inline-flex p-3 bg-brand-50 text-brand-600 rounded-2xl mb-3 shadow-inner">
              <Activity className="w-10 h-10 text-blue-600" />
            </div>
            <h1 className="text-2xl font-bold text-slate-900">Health360 Portal</h1>
            <p className="text-xs text-slate-500 mt-1">Enterprise Clinical Directory & Snowflake dbt Platform</p>
          </div>

          {/* Quick Demo Switcher */}
          <div className="mb-5 p-3 bg-slate-50 rounded-xl border border-slate-200">
            <p className="text-xs font-semibold text-slate-600 mb-2 text-center">Quick Demo Login Presets:</p>
            <div className="grid grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => setDemoLogin('doctor')}
                className={`py-1.5 px-2 text-xs rounded-lg font-medium transition ${loginForm.username === 'dr.smith' ? 'bg-blue-600 text-white shadow' : 'bg-white text-slate-700 border hover:bg-slate-100'}`}
              >
                👨‍⚕️ Doctor
              </button>
              <button
                type="button"
                onClick={() => setDemoLogin('nurse')}
                className={`py-1.5 px-2 text-xs rounded-lg font-medium transition ${loginForm.username === 'nurse.sarah' ? 'bg-blue-600 text-white shadow' : 'bg-white text-slate-700 border hover:bg-slate-100'}`}
              >
                👩‍⚕️ Nurse
              </button>
              <button
                type="button"
                onClick={() => setDemoLogin('patient')}
                className={`py-1.5 px-2 text-xs rounded-lg font-medium transition ${loginForm.username === 'pat.john' ? 'bg-blue-600 text-white shadow' : 'bg-white text-slate-700 border hover:bg-slate-100'}`}
              >
                👤 Patient
              </button>
            </div>
          </div>

          <form onSubmit={handleLogin} className="space-y-4">
            {authError && (
              <div className="p-3 bg-red-50 text-red-700 text-xs rounded-lg flex items-center gap-2 border border-red-200">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{authError}</span>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Username / ID</label>
              <input
                type="text"
                value={loginForm.username}
                onChange={(e) => setLoginForm({ ...loginForm, username: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"
                placeholder="dr.smith or pat.john"
                required
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Password</label>
              <input
                type="password"
                value={loginForm.password}
                onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"
                placeholder="••••••••"
                required
              />
            </div>

            <button
              type="submit"
              disabled={authLoading}
              className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg text-sm transition shadow-md disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {authLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Shield className="w-4 h-4" />}
              <span>{authLoading ? 'Verifying...' : 'Sign In to Portal'}</span>
            </button>
          </form>

          <div className="mt-6 pt-4 border-t text-center text-xs text-slate-400">
            <span>Powered by Snowflake RAW + dbt Core + Streamlit</span>
          </div>
        </div>
      </div>
    );
  }

  // ---------------------------------------------------------------------------
  // 2. AUTHENTICATED PORTAL LAYOUT
  // ---------------------------------------------------------------------------
  const isStaff = user.role === 'doctor' || user.role === 'nurse';

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Top Navbar */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-600 text-white rounded-xl shadow-md">
              <Activity className="w-6 h-6" />
            </div>
            <div>
              <span className="font-extrabold text-slate-900 text-lg tracking-tight">Health360</span>
              <span className="ml-2 text-xs px-2 py-0.5 bg-blue-50 text-blue-700 font-semibold rounded-full border border-blue-200">
                {user.role.toUpperCase()} PORTAL
              </span>
            </div>
          </div>

          {/* Center Pipeline Status Badge */}
          <div className="hidden md:flex items-center gap-2 px-3 py-1 bg-slate-50 border rounded-full text-xs">
            <Database className="w-3.5 h-3.5 text-slate-500" />
            <span className="text-slate-600">dbt Pipeline:</span>
            {pipelineStatus.status === 'running' ? (
              <span className="flex items-center gap-1 text-amber-600 font-semibold">
                <RefreshCw className="w-3 h-3 animate-spin" /> Transforming...
              </span>
            ) : pipelineStatus.status === 'success' ? (
              <span className="flex items-center gap-1 text-emerald-600 font-semibold">
                <CheckCircle className="w-3 h-3" /> Ready (Marts Live)
              </span>
            ) : pipelineStatus.status === 'failed' ? (
              <span className="flex items-center gap-1 text-red-600 font-semibold">
                <AlertTriangle className="w-3 h-3" /> Failed
              </span>
            ) : (
              <span className="text-slate-500">Idle</span>
            )}
          </div>

          {/* User Badge & Logout */}
          <div className="flex items-center gap-4">
            <div className="text-right hidden sm:block">
              <p className="text-xs font-bold text-slate-800">{user.full_name}</p>
              <p className="text-[11px] text-slate-500">{user.department || user.patient_id || user.email}</p>
            </div>
            <button
              onClick={handleLogout}
              className="p-2 text-slate-500 hover:text-red-600 hover:bg-red-50 rounded-lg transition"
              title="Sign Out"
            >
              <LogOut className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex space-x-1 border-t border-slate-100 overflow-x-auto">
          {isStaff && (
            <>
              <button
                onClick={() => setActiveTab('patients')}
                className={`py-3 px-4 text-xs font-semibold border-b-2 flex items-center gap-2 transition ${activeTab === 'patients' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500 hover:text-slate-700'}`}
              >
                <Users className="w-4 h-4" /> All Patients Directory
              </button>
              <button
                onClick={() => setActiveTab('new-patient')}
                className={`py-3 px-4 text-xs font-semibold border-b-2 flex items-center gap-2 transition ${activeTab === 'new-patient' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500 hover:text-slate-700'}`}
              >
                <UserPlus className="w-4 h-4" /> Register Patient (Partial/New)
              </button>
              <button
                onClick={() => setActiveTab('csv-upload')}
                className={`py-3 px-4 text-xs font-semibold border-b-2 flex items-center gap-2 transition ${activeTab === 'csv-upload' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500 hover:text-slate-700'}`}
              >
                <UploadCloud className="w-4 h-4" /> Bulk CSV Ingestion
              </button>
            </>
          )}

          {!isStaff && (
            <button
              onClick={() => setActiveTab('my-record')}
              className={`py-3 px-4 text-xs font-semibold border-b-2 flex items-center gap-2 transition ${activeTab === 'my-record' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500 hover:text-slate-700'}`}
            >
              <FileText className="w-4 h-4" /> My Health Records
            </button>
          )}

          <button
            onClick={() => setActiveTab('analytics')}
            className={`py-3 px-4 text-xs font-semibold border-b-2 flex items-center gap-2 transition ${activeTab === 'analytics' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500 hover:text-slate-700'}`}
          >
            <BarChart3 className="w-4 h-4" /> Streamlit Analytics Dashboard
          </button>

          {isStaff && (
            <button
              onClick={() => setActiveTab('pipeline')}
              className={`py-3 px-4 text-xs font-semibold border-b-2 flex items-center gap-2 transition ${activeTab === 'pipeline' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500 hover:text-slate-700'}`}
            >
              <Database className="w-4 h-4" /> Snowflake & dbt Monitor
            </button>
          )}
        </div>
      </header>

      {/* Main Body */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex-1 w-full">
        {/* ================================================================= */}
        {/* TAB 1: ALL PATIENTS DIRECTORY (DOCTOR / NURSE) */}
        {/* ================================================================= */}
        {activeTab === 'patients' && isStaff && (
          <div className="space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-xl font-bold text-slate-900">Patients Directory</h2>
                  <span className="px-2.5 py-0.5 bg-blue-100 text-blue-800 text-xs font-bold rounded-full">
                    {patients.length} Patients
                  </span>
                </div>
                <p className="text-xs text-slate-500">Live clinical repository synchronized with Snowflake MARTS</p>
              </div>
              <div className="flex items-center gap-2">
                <div className="relative">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    placeholder="Search name, ID, city..."
                    value={searchQuery}
                    onChange={(e) => {
                      setSearchQuery(e.target.value);
                      fetchPatientsList(e.target.value);
                    }}
                    className="pl-9 pr-4 py-2 border rounded-lg text-xs w-64 focus:ring-2 focus:ring-blue-500 focus:outline-none bg-white"
                  />
                </div>
                <button
                  onClick={() => fetchPatientsList(searchQuery)}
                  className="p-2 border rounded-lg bg-white hover:bg-slate-50 text-slate-600"
                  title="Refresh"
                >
                  <RefreshCw className={`w-4 h-4 ${loadingPatients ? 'animate-spin' : ''}`} />
                </button>
              </div>
            </div>

            {/* Patients Table with Pagination */}
            <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-slate-600">
                  <thead className="bg-slate-50 text-slate-700 uppercase font-semibold border-b">
                    <tr>
                      <th className="px-4 py-3">Patient ID</th>
                      <th className="px-4 py-3">Full Name</th>
                      <th className="px-4 py-3">Age / Gender</th>
                      <th className="px-4 py-3">City</th>
                      <th className="px-4 py-3">Blood Group</th>
                      <th className="px-4 py-3">Primary Condition</th>
                      <th className="px-4 py-3">Risk Tier</th>
                      <th className="px-4 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {patients.length === 0 ? (
                      <tr>
                        <td colSpan="8" className="text-center py-8 text-slate-400">
                          {loadingPatients ? 'Loading patient records...' : 'No patient records found matching search query.'}
                        </td>
                      </tr>
                    ) : (
                      patients.slice((currentPage - 1) * pageSize, currentPage * pageSize).map((pat) => (
                        <tr key={pat.patient_id} className="hover:bg-blue-50/40 transition">
                          <td className="px-4 py-3 font-mono font-medium text-blue-600">{pat.patient_id}</td>
                          <td className="px-4 py-3 font-semibold text-slate-900">
                            {pat.first_name} {pat.last_name}
                          </td>
                          <td className="px-4 py-3">{pat.age || 40} yrs • {pat.gender}</td>
                          <td className="px-4 py-3">{pat.city || 'N/A'}</td>
                          <td className="px-4 py-3">
                            <span className="px-2 py-0.5 bg-red-50 text-red-700 font-bold rounded-md border border-red-200">
                              {pat.blood_group || 'O+'}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-slate-700 font-medium truncate max-w-xs">
                            {pat.primary_condition || 'Routine Clinical Care'}
                          </td>
                          <td className="px-4 py-3">
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                              (pat.risk_level || 'LOW') === 'HIGH' ? 'bg-red-100 text-red-800' :
                              (pat.risk_level || 'LOW') === 'MEDIUM' ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-emerald-800'
                            }`}>
                              {pat.risk_level || 'LOW'}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-right">
                            <button
                              onClick={() => fetchPatientDeepDive(pat.patient_id)}
                              className="px-3 py-1.5 bg-blue-50 text-blue-700 hover:bg-blue-600 hover:text-white rounded-lg text-xs font-semibold transition border border-blue-200 shadow-sm"
                            >
                              Inspect 360
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>

              {/* Pagination Controls Footer */}
              {patients.length > 0 && (
                <div className="px-4 py-3 bg-slate-50 border-t border-slate-200 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-600">
                  <div className="flex items-center gap-2">
                    <span>Showing</span>
                    <span className="font-bold text-slate-900">
                      {(currentPage - 1) * pageSize + 1} - {Math.min(currentPage * pageSize, patients.length)}
                    </span>
                    <span>of</span>
                    <span className="font-bold text-slate-900">{patients.length}</span>
                    <span>patients</span>
                    <span className="mx-2 text-slate-300">|</span>
                    <span>Rows per page:</span>
                    <select
                      value={pageSize}
                      onChange={(e) => {
                        setPageSize(Number(e.target.value));
                        setCurrentPage(1);
                      }}
                      className="px-2 py-1 bg-white border rounded text-xs focus:ring-1 focus:ring-blue-500 font-medium"
                    >
                      <option value={15}>15</option>
                      <option value={20}>20</option>
                      <option value={50}>50</option>
                      <option value={100}>100</option>
                    </select>
                  </div>

                  <div className="flex items-center gap-1">
                    <button
                      onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                      disabled={currentPage === 1}
                      className="px-3 py-1 bg-white border rounded-md font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-40 transition shadow-sm"
                    >
                      Previous
                    </button>
                    <span className="px-3 py-1 font-semibold text-slate-800">
                      Page {currentPage} of {Math.max(1, Math.ceil(patients.length / pageSize))}
                    </span>
                    <button
                      onClick={() => setCurrentPage((p) => Math.min(Math.ceil(patients.length / pageSize), p + 1))}
                      disabled={currentPage >= Math.ceil(patients.length / pageSize)}
                      className="px-3 py-1 bg-white border rounded-md font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-40 transition shadow-sm"
                    >
                      Next
                    </button>
                  </div>
                </div>
              )}
            </div>

            {/* Deep Dive Inspect Modal / Drawer */}
            {inspectModalOpen && patientDetail && patientDetail.profile && (
              <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto">
                <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 max-w-4xl w-full p-6 sm:p-8 space-y-6 max-h-[90vh] overflow-y-auto">
                  {/* Modal Header */}
                  <div className="flex items-start justify-between border-b pb-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-mono px-2.5 py-0.5 bg-blue-100 text-blue-800 rounded-md font-bold">
                          {patientDetail.profile.patient_id}
                        </span>
                        <span className="px-2 py-0.5 bg-red-100 text-red-800 text-xs font-bold rounded-md">
                          Blood Group: {patientDetail.profile.blood_group || 'O+'}
                        </span>
                        <span className={`px-2 py-0.5 rounded-full text-xs font-bold ${
                          (patientDetail.profile.risk_level || 'LOW') === 'HIGH' ? 'bg-red-100 text-red-800' :
                          (patientDetail.profile.risk_level || 'LOW') === 'MEDIUM' ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-emerald-800'
                        }`}>
                          Risk Tier: {patientDetail.profile.risk_level || 'LOW'}
                        </span>
                      </div>
                      <h3 className="text-2xl font-extrabold text-slate-900 mt-2">
                        {patientDetail.profile.first_name} {patientDetail.profile.last_name}
                      </h3>
                      <p className="text-xs font-semibold text-blue-700 mt-0.5 flex items-center gap-1.5">
                        <Stethoscope className="w-3.5 h-3.5" /> Primary Diagnosis: {patientDetail.profile.primary_condition || 'Routine Outpatient Care'}
                      </p>
                    </div>
                    <button
                      onClick={() => setInspectModalOpen(false)}
                      className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-bold transition"
                    >
                      Close ✕
                    </button>
                  </div>

                  {/* Vitals & Clinical Metrics Panel */}
                  <div className="space-y-2">
                    <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-1.5">
                      <HeartPulse className="w-4 h-4 text-red-600" /> Patient Vitals & Clinical Triage Panel
                    </h4>
                    <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3">
                      <div className="p-3 bg-slate-50 border rounded-xl">
                        <p className="text-[10px] text-slate-400 font-semibold uppercase">Blood Pressure</p>
                        <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.blood_pressure || '120/80 mmHg'}</p>
                      </div>
                      <div className="p-3 bg-slate-50 border rounded-xl">
                        <p className="text-[10px] text-slate-400 font-semibold uppercase">Heart Rate</p>
                        <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.heart_rate || '72 bpm'}</p>
                      </div>
                      <div className="p-3 bg-slate-50 border rounded-xl">
                        <p className="text-[10px] text-slate-400 font-semibold uppercase">Oxygen SpO2</p>
                        <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.spo2 || '98%'}</p>
                      </div>
                      <div className="p-3 bg-slate-50 border rounded-xl">
                        <p className="text-[10px] text-slate-400 font-semibold uppercase">Body Temp</p>
                        <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.temperature || '98.6 °F'}</p>
                      </div>
                      <div className="p-3 bg-slate-50 border rounded-xl">
                        <p className="text-[10px] text-slate-400 font-semibold uppercase">BMI</p>
                        <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.bmi || '23.5 kg/m²'}</p>
                      </div>
                      <div className="p-3 bg-slate-50 border rounded-xl">
                        <p className="text-[10px] text-slate-400 font-semibold uppercase">Respiratory Rate</p>
                        <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.respiratory_rate || '16 /min'}</p>
                      </div>
                    </div>
                  </div>

                  {/* Demographics & Allergies */}
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3 bg-slate-50/80 p-4 rounded-xl border">
                    <div>
                      <p className="text-[10px] text-slate-400 font-semibold">City / Location</p>
                      <p className="font-semibold text-slate-800 text-xs">{patientDetail.profile.city || 'N/A'}</p>
                    </div>
                    <div>
                      <p className="text-[10px] text-slate-400 font-semibold">Known Drug Allergies</p>
                      <p className="font-semibold text-red-700 text-xs">{patientDetail.profile.allergies || 'NKDA'}</p>
                    </div>
                    <div>
                      <p className="text-[10px] text-slate-400 font-semibold">Smoking Status</p>
                      <p className="font-semibold text-slate-800 text-xs">{patientDetail.profile.smoking_status || 'Non-Smoker'}</p>
                    </div>
                    <div>
                      <p className="text-[10px] text-slate-400 font-semibold">Emergency Contact</p>
                      <p className="font-semibold text-slate-800 text-xs">{patientDetail.profile.emergency_contact || '+1 (555) 019-2834'}</p>
                    </div>
                  </div>

                  {/* Sub-tables: Appointments, Labs, Rx */}
                  <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    {/* Appointments */}
                    <div className="border rounded-xl p-4 bg-white shadow-xs">
                      <h4 className="text-xs font-bold text-slate-800 flex items-center gap-1.5 mb-3">
                        <Calendar className="w-4 h-4 text-blue-600" /> Outpatient Encounters ({patientDetail.appointments?.length || 0})
                      </h4>
                      <div className="space-y-2 max-h-56 overflow-y-auto text-xs">
                        {patientDetail.appointments?.length === 0 ? (
                          <p className="text-slate-400 text-xs py-2">No visits recorded.</p>
                        ) : (
                          patientDetail.appointments?.map((a, idx) => (
                            <div key={idx} className="p-2.5 bg-slate-50 rounded-lg border flex justify-between items-center">
                              <div>
                                <p className="font-bold text-slate-800">{a.appointment_date}</p>
                                <p className="text-[11px] text-slate-500">{a.visit_type || 'Consultation'} • Provider: {a.doctor_id}</p>
                              </div>
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${a.status === 'Completed' ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-700'}`}>
                                {a.status}
                              </span>
                            </div>
                          ))
                        )}
                      </div>
                    </div>

                    {/* Diagnostic Lab Reports */}
                    <div className="border rounded-xl p-4 bg-white shadow-xs">
                      <h4 className="text-xs font-bold text-slate-800 flex items-center gap-1.5 mb-3">
                        <HeartPulse className="w-4 h-4 text-purple-600" /> Diagnostic Lab Reports ({patientDetail.lab_results?.length || 0})
                      </h4>
                      <div className="space-y-2 max-h-56 overflow-y-auto text-xs">
                        {patientDetail.lab_results?.length === 0 ? (
                          <p className="text-slate-400 text-xs py-2">No lab tests on file.</p>
                        ) : (
                          patientDetail.lab_results?.map((l, idx) => (
                            <div key={idx} className="p-2.5 bg-slate-50 rounded-lg border flex justify-between items-center">
                              <div>
                                <p className="font-bold text-slate-800">{l.test_type}: {l.result_value} {l.unit}</p>
                                <p className="text-[10px] text-slate-400">Normal Range: {l.normal_range_min} - {l.normal_range_max} {l.unit}</p>
                              </div>
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${l.normality_flag === 'HIGH' || l.normality_flag === 'LOW' ? 'bg-red-100 text-red-800' : 'bg-emerald-100 text-emerald-800'}`}>
                                {l.normality_flag || 'NORMAL'}
                              </span>
                            </div>
                          ))
                        )}
                      </div>
                    </div>

                    {/* Active Prescriptions */}
                    <div className="border rounded-xl p-4 bg-white shadow-xs">
                      <h4 className="text-xs font-bold text-slate-800 flex items-center gap-1.5 mb-3">
                        <Pill className="w-4 h-4 text-amber-600" /> Active Medications ({patientDetail.prescriptions?.length || 0})
                      </h4>
                      <div className="space-y-2 max-h-56 overflow-y-auto text-xs">
                        {patientDetail.prescriptions?.length === 0 ? (
                          <p className="text-slate-400 text-xs py-2">No active prescriptions.</p>
                        ) : (
                          patientDetail.prescriptions?.map((rx, idx) => (
                            <div key={idx} className="p-2.5 bg-slate-50 rounded-lg border">
                              <p className="font-bold text-slate-800">{rx.medication}</p>
                              <p className="text-[11px] text-slate-500">{rx.dosage} • {rx.duration_in_days} days regimen</p>
                            </div>
                          ))
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ================================================================= */}
        {/* TAB 2: REGISTER SINGLE PATIENT (PARTIAL / NULLS ALLOWED) */}
        {/* ================================================================= */}
        {activeTab === 'new-patient' && isStaff && (
          <div className="max-w-2xl mx-auto bg-white rounded-2xl shadow-sm border border-slate-200 p-8 space-y-6">
            <div>
              <h2 className="text-xl font-bold text-slate-900">Register Patient Record</h2>
              <p className="text-xs text-slate-500 mt-1">
                Enter available patient details. Fields not yet known (contact, lab orders) can remain blank (saved as NULL in Snowflake).
              </p>
            </div>

            {formMsg && (
              <div className={`p-4 rounded-xl text-xs flex items-center gap-2 border ${formMsg.type === 'success' ? 'bg-emerald-50 text-emerald-800 border-emerald-200' : 'bg-red-50 text-red-800 border-red-200'}`}>
                {formMsg.type === 'success' ? <CheckCircle className="w-4 h-4 shrink-0" /> : <AlertTriangle className="w-4 h-4 shrink-0" />}
                <span>{formMsg.text}</span>
              </div>
            )}

            {generatedCreds && (
              <div className="p-4 bg-blue-50 border border-blue-200 rounded-xl space-y-2">
                <p className="text-xs font-bold text-blue-900 flex items-center gap-1.5">
                  <Key className="w-4 h-4" /> Auto-Generated Patient Login Credentials:
                </p>
                <div className="grid grid-cols-2 gap-4 text-xs font-mono bg-white p-3 rounded-lg border border-blue-100">
                  <div>
                    <span className="text-slate-400">Username: </span>
                    <span className="font-bold text-slate-800">{generatedCreds.username}</span>
                  </div>
                  <div>
                    <span className="text-slate-400">Password: </span>
                    <span className="font-bold text-blue-700">{generatedCreds.generated_password}</span>
                  </div>
                </div>
              </div>
            )}

            <form onSubmit={handleCreatePatient} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">First Name *</label>
                  <input
                    type="text"
                    required
                    value={newPatient.first_name}
                    onChange={(e) => setNewPatient({ ...newPatient, first_name: e.target.value })}
                    className="w-full px-3 py-2 border rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
                    placeholder="E.g. Emily"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Last Name *</label>
                  <input
                    type="text"
                    required
                    value={newPatient.last_name}
                    onChange={(e) => setNewPatient({ ...newPatient, last_name: e.target.value })}
                    className="w-full px-3 py-2 border rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
                    placeholder="E.g. Watson"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Date of Birth</label>
                  <input
                    type="date"
                    value={newPatient.date_of_birth}
                    onChange={(e) => setNewPatient({ ...newPatient, date_of_birth: e.target.value })}
                    className="w-full px-3 py-2 border rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Gender</label>
                  <select
                    value={newPatient.gender}
                    onChange={(e) => setNewPatient({ ...newPatient, gender: e.target.value })}
                    className="w-full px-3 py-2 border rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none bg-white"
                  >
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">City (Optional)</label>
                  <input
                    type="text"
                    value={newPatient.city}
                    onChange={(e) => setNewPatient({ ...newPatient, city: e.target.value })}
                    className="w-full px-3 py-2 border rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
                    placeholder="Springfield"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Blood Group (Optional)</label>
                  <select
                    value={newPatient.blood_group}
                    onChange={(e) => setNewPatient({ ...newPatient, blood_group: e.target.value })}
                    className="w-full px-3 py-2 border rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none bg-white"
                  >
                    <option value="A+">A+</option>
                    <option value="A-">A-</option>
                    <option value="B+">B+</option>
                    <option value="B-">B-</option>
                    <option value="AB+">AB+</option>
                    <option value="AB-">AB-</option>
                    <option value="O+">O+</option>
                    <option value="O-">O-</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Contact Number (Optional)</label>
                  <input
                    type="text"
                    value={newPatient.contact_number}
                    onChange={(e) => setNewPatient({ ...newPatient, contact_number: e.target.value })}
                    className="w-full px-3 py-2 border rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
                    placeholder="555-0199"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Email (Optional)</label>
                  <input
                    type="email"
                    value={newPatient.email}
                    onChange={(e) => setNewPatient({ ...newPatient, email: e.target.value })}
                    className="w-full px-3 py-2 border rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
                    placeholder="patient@example.com"
                  />
                </div>
              </div>

              <div className="flex items-center gap-2 pt-2">
                <input
                  type="checkbox"
                  id="auto_auth"
                  checked={newPatient.auto_generate_auth}
                  onChange={(e) => setNewPatient({ ...newPatient, auto_generate_auth: e.target.checked })}
                  className="rounded text-blue-600"
                />
                <label htmlFor="auto_auth" className="text-xs text-slate-700">
                  Auto-generate login credentials for this patient
                </label>
              </div>

              <button
                type="submit"
                className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-lg text-xs transition shadow flex items-center justify-center gap-2"
              >
                <UserCheck className="w-4 h-4" />
                <span>Save Patient & Trigger dbt Build</span>
              </button>
            </form>
          </div>
        )}

        {/* ================================================================= */}
        {/* TAB 3: BULK CSV INGESTION (DOCTOR / NURSE) */}
        {/* ================================================================= */}
        {activeTab === 'csv-upload' && isStaff && (
          <div className="max-w-2xl mx-auto bg-white rounded-2xl shadow-sm border border-slate-200 p-8 space-y-6">
            <div>
              <h2 className="text-xl font-bold text-slate-900">Bulk CSV Ingestion</h2>
              <p className="text-xs text-slate-500 mt-1">
                Upload clinical data files. Records are appended to Snowflake RAW and dbt build triggers automatically without cloud dependencies.
              </p>
            </div>

            {uploadMsg && (
              <div className={`p-4 rounded-xl text-xs flex items-center gap-2 border ${uploadMsg.type === 'success' ? 'bg-emerald-50 text-emerald-800 border-emerald-200' : 'bg-red-50 text-red-800 border-red-200'}`}>
                {uploadMsg.type === 'success' ? <CheckCircle className="w-4 h-4 shrink-0" /> : <AlertTriangle className="w-4 h-4 shrink-0" />}
                <span>{uploadMsg.text}</span>
              </div>
            )}

            <form onSubmit={handleUploadCSV} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Target RAW Dataset</label>
                <select
                  value={uploadTable}
                  onChange={(e) => setUploadTable(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none bg-white"
                >
                  <option value="patients">Patients (RAW_PATIENTS)</option>
                  <option value="appointments">Appointments (RAW_APPOINTMENTS)</option>
                  <option value="lab_results">Lab Results (RAW_LAB_RESULTS)</option>
                  <option value="prescriptions">Prescriptions (RAW_PRESCRIPTIONS)</option>
                  <option value="doctors">Doctors (RAW_DOCTORS)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Select CSV File</label>
                <input
                  type="file"
                  accept=".csv"
                  onChange={(e) => setUploadFile(e.target.files[0])}
                  className="w-full px-3 py-2 border rounded-lg text-xs bg-slate-50 focus:outline-none"
                  required
                />
              </div>

              <button
                type="submit"
                disabled={uploadLoading || !uploadFile}
                className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-lg text-xs transition shadow flex items-center justify-center gap-2 disabled:opacity-50"
              >
                {uploadLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <UploadCloud className="w-4 h-4" />}
                <span>{uploadLoading ? 'Ingesting & Transforming...' : 'Upload & Trigger dbt Build'}</span>
              </button>
            </form>
          </div>
        )}

        {/* ================================================================= */}
        {/* TAB 4: MY HEALTH RECORD (PATIENT VIEW ONLY) */}
        {/* ================================================================= */}
        {activeTab === 'my-record' && !isStaff && (
          <div className="space-y-6">
            <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-bold px-2 py-0.5 bg-blue-100 text-blue-800 rounded">
                    {user.patient_id}
                  </span>
                  <span className="px-2 py-0.5 bg-red-100 text-red-800 text-xs font-bold rounded-md">
                    Blood Group: {patientDetail?.profile?.blood_group || 'O+'}
                  </span>
                </div>
                <h2 className="text-2xl font-bold text-slate-900 mt-1">{user.full_name}</h2>
                <p className="text-xs font-semibold text-blue-700 mt-0.5 flex items-center gap-1.5">
                  <Stethoscope className="w-3.5 h-3.5" /> Primary Diagnosis: {patientDetail?.profile?.primary_condition || 'Routine Outpatient Care'}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs px-3 py-1 bg-emerald-50 text-emerald-700 font-semibold rounded-full border border-emerald-200 flex items-center gap-1.5">
                  <Shield className="w-3.5 h-3.5" /> HIPAA RLS Protected
                </span>
              </div>
            </div>

            {/* Vitals & Clinical Triage Panel */}
            {patientDetail && patientDetail.profile && (
              <div className="bg-white p-6 rounded-2xl shadow-sm border space-y-3">
                <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-1.5">
                  <HeartPulse className="w-4 h-4 text-red-600" /> My Recent Clinical Vitals
                </h3>
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                  <div className="p-3 bg-slate-50 border rounded-xl">
                    <p className="text-[10px] text-slate-400 font-semibold uppercase">Blood Pressure</p>
                    <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.blood_pressure || '120/80 mmHg'}</p>
                  </div>
                  <div className="p-3 bg-slate-50 border rounded-xl">
                    <p className="text-[10px] text-slate-400 font-semibold uppercase">Heart Rate</p>
                    <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.heart_rate || '72 bpm'}</p>
                  </div>
                  <div className="p-3 bg-slate-50 border rounded-xl">
                    <p className="text-[10px] text-slate-400 font-semibold uppercase">Oxygen SpO2</p>
                    <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.spo2 || '98%'}</p>
                  </div>
                  <div className="p-3 bg-slate-50 border rounded-xl">
                    <p className="text-[10px] text-slate-400 font-semibold uppercase">Body Temp</p>
                    <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.temperature || '98.6 °F'}</p>
                  </div>
                  <div className="p-3 bg-slate-50 border rounded-xl">
                    <p className="text-[10px] text-slate-400 font-semibold uppercase">BMI</p>
                    <p className="font-bold text-slate-800 text-sm">{patientDetail.profile.vitals?.bmi || '23.5 kg/m²'}</p>
                  </div>
                  <div className="p-3 bg-slate-50 border rounded-xl">
                    <p className="text-[10px] text-slate-400 font-semibold uppercase">Allergies</p>
                    <p className="font-bold text-red-700 text-xs truncate">{patientDetail.profile.allergies || 'NKDA'}</p>
                  </div>
                </div>
              </div>
            )}

            {/* Patient Clinical Cards */}
            {patientDetail && (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {/* Visits */}
                <div className="bg-white p-5 rounded-2xl shadow-sm border space-y-3">
                  <h3 className="text-xs font-bold text-slate-800 flex items-center gap-2">
                    <Calendar className="w-4 h-4 text-blue-600" /> My Appointment Encounters ({patientDetail.appointments?.length || 0})
                  </h3>
                  <div className="space-y-2 max-h-60 overflow-y-auto text-xs">
                    {patientDetail.appointments?.length === 0 ? (
                      <p className="text-slate-400 text-xs py-2">No visits recorded.</p>
                    ) : (
                      patientDetail.appointments?.map((a, i) => (
                        <div key={i} className="p-3 bg-slate-50 rounded-xl border flex justify-between items-center">
                          <div>
                            <p className="font-semibold text-slate-900">{a.appointment_date}</p>
                            <p className="text-[11px] text-slate-500">{a.visit_type || 'Consultation'} • Provider: {a.doctor_id}</p>
                          </div>
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${a.status === 'Completed' ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-700'}`}>
                            {a.status}
                          </span>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                {/* Lab Results */}
                <div className="bg-white p-5 rounded-2xl shadow-sm border space-y-3">
                  <h3 className="text-xs font-bold text-slate-800 flex items-center gap-2">
                    <HeartPulse className="w-4 h-4 text-purple-600" /> My Lab Biomarkers ({patientDetail.lab_results?.length || 0})
                  </h3>
                  <div className="space-y-2 max-h-60 overflow-y-auto text-xs">
                    {patientDetail.lab_results?.length === 0 ? (
                      <p className="text-slate-400 text-xs py-2">No lab tests on file.</p>
                    ) : (
                      patientDetail.lab_results?.map((l, i) => (
                        <div key={i} className="p-3 bg-slate-50 rounded-xl border flex justify-between items-center">
                          <div>
                            <p className="font-semibold text-slate-900">{l.test_type}: {l.result_value} {l.unit}</p>
                            <p className="text-[10px] text-slate-400">Normal: {l.normal_range_min} - {l.normal_range_max} {l.unit}</p>
                          </div>
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${l.normality_flag === 'HIGH' || l.normality_flag === 'LOW' ? 'bg-red-100 text-red-800' : 'bg-emerald-100 text-emerald-800'}`}>
                            {l.normality_flag || 'NORMAL'}
                          </span>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                {/* Prescriptions */}
                <div className="bg-white p-5 rounded-2xl shadow-sm border space-y-3">
                  <h3 className="text-xs font-bold text-slate-800 flex items-center gap-2">
                    <Pill className="w-4 h-4 text-amber-600" /> My Active Medications ({patientDetail.prescriptions?.length || 0})
                  </h3>
                  <div className="space-y-2 max-h-60 overflow-y-auto text-xs">
                    {patientDetail.prescriptions?.length === 0 ? (
                      <p className="text-slate-400 text-xs py-2">No active prescriptions.</p>
                    ) : (
                      patientDetail.prescriptions?.map((rx, i) => (
                        <div key={i} className="p-3 bg-slate-50 rounded-xl border">
                          <p className="font-bold text-slate-800">{rx.medication}</p>
                          <p className="text-[11px] text-slate-500">{rx.dosage} • {rx.duration_in_days} days regimen</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ================================================================= */}
        {/* TAB 5: EMBEDDED STREAMLIT ANALYTICS DASHBOARD */}
        {/* ================================================================= */}
        {activeTab === 'analytics' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-xl font-bold text-slate-900">Clinical Intelligence & Streamlit Analytics</h2>
                <p className="text-xs text-slate-500">
                  {isStaff
                    ? 'Interactive Snowflake Snowpark visualizations and cross-dimensional filtering'
                    : `Filtered longitudinal health analytics for Patient ${user.patient_id}`}
                </p>
              </div>
              <a
                href={`http://localhost:8501?role=${user.role}&patient_id=${user.patient_id || ''}`}
                target="_blank"
                rel="noreferrer"
                className="text-xs text-blue-600 hover:text-blue-800 flex items-center gap-1 font-semibold"
              >
                Open in Full Window <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>

            {/* Embedded Streamlit Iframe */}
            <div className="w-full h-[850px] bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
              <iframe
                src={`http://localhost:8501?role=${user.role}&patient_id=${user.patient_id || ''}`}
                className="w-full h-full border-0"
                title="Health360 Streamlit Dashboard"
              />
            </div>
          </div>
        )}

        {/* ================================================================= */}
        {/* TAB 6: SNOWFLAKE & dbt PIPELINE MONITOR */}
        {/* ================================================================= */}
        {activeTab === 'pipeline' && isStaff && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-xl font-bold text-slate-900">Snowflake & dbt Core Pipeline Monitor</h2>
                <p className="text-xs text-slate-500">Live execution monitor for local dbt build transformations</p>
              </div>
              <button
                onClick={handleTriggerDbtManual}
                disabled={refreshingPipeline || pipelineStatus.status === 'running'}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold flex items-center gap-2 shadow transition disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${refreshingPipeline ? 'animate-spin' : ''}`} />
                <span>Rebuild dbt Marts</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="p-4 bg-white rounded-xl border shadow-sm">
                <p className="text-xs text-slate-400">Pipeline Status</p>
                <p className="text-lg font-bold text-slate-800 uppercase mt-1">{pipelineStatus.status}</p>
              </div>
              <div className="p-4 bg-white rounded-xl border shadow-sm">
                <p className="text-xs text-slate-400">Trigger Source</p>
                <p className="text-sm font-semibold text-slate-800 mt-1">{pipelineStatus.trigger_source || 'Manual'}</p>
              </div>
              <div className="p-4 bg-white rounded-xl border shadow-sm">
                <p className="text-xs text-slate-400">Last Build Time</p>
                <p className="text-sm font-semibold text-slate-800 mt-1">
                  {pipelineStatus.last_run_time ? new Date(pipelineStatus.last_run_time).toLocaleTimeString() : 'N/A'}
                </p>
              </div>
              <div className="p-4 bg-white rounded-xl border shadow-sm">
                <p className="text-xs text-slate-400">Build Duration</p>
                <p className="text-sm font-semibold text-slate-800 mt-1">{pipelineStatus.last_duration_seconds || 0}s</p>
              </div>
            </div>

            {/* Execution Console */}
            <div className="bg-slate-900 text-slate-100 rounded-2xl p-5 shadow-inner font-mono text-xs">
              <p className="text-slate-400 text-[11px] mb-3 border-b border-slate-800 pb-2">
                Console Output (dbt build --profiles-dir .):
              </p>
              <pre className="overflow-x-auto whitespace-pre-wrap max-h-96 text-emerald-400">
                {pipelineStatus.recent_logs || 'No execution logs recorded yet.'}
              </pre>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
