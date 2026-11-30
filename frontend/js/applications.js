/**
 * InternAI - Internship Application Tracking System JavaScript Client
 * Manages full lifecycle tracking, stage timelines, status updates,
 * interview schedules, Chart.js visualizations, and database synchronization.
 */

// Global State
let currentUser = null;
let currentStatusFilter = 'all';
let currentSearchTerm = '';
let currentPage = 1;
let totalPages = 1;
let appToDeleteId = null;

let charts = {
  statusDistribution: null,
  monthlyActivity: null
};

// =============================================================================
// DOMContentLoaded Initialization
// =============================================================================
document.addEventListener('DOMContentLoaded', async () => {
  // Mobile sidebar toggle
  const sidebarToggle = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener('click', () => {
      sidebar.classList.toggle('show');
    });
  }

  // Verify auth session
  const authOk = await verifyAuthSession();
  if (!authOk) return;

  // Setup event listeners
  setupEventListeners();

  // Load initial data
  await Promise.all([
    loadAvailableInternships(),
    loadApplicationStats(),
    loadApplicationCalendar(),
    loadApplications()
  ]);
});

// =============================================================================
// 1. Session & User Verification
// =============================================================================
async function verifyAuthSession() {
  try {
    const res = await fetch('/api/auth/me', { credentials: 'include' });
    if (!res.ok) {
      window.location.href = 'login.html';
      return false;
    }
    const data = await res.json();
    if (!data.authenticated || !data.user) {
      window.location.href = 'login.html';
      return false;
    }

    currentUser = data.user;
    updateUserInterface(currentUser);
    return true;
  } catch (err) {
    console.error('Session check failed:', err);
    window.location.href = 'login.html';
    return false;
  }
}

function updateUserInterface(user) {
  const nameEl = document.getElementById('sidebarUserName');
  const domainEl = document.getElementById('sidebarUserDomain');
  const initialsEl = document.getElementById('sidebarUserInitials');
  const greetingEl = document.getElementById('bannerGreeting');

  const fullName = user.profile?.full_name || user.username || 'Student';
  if (nameEl) nameEl.textContent = fullName;
  if (greetingEl) greetingEl.textContent = `Welcome, ${fullName} – Application Pipeline`;

  const domain = user.profile?.career_interest || user.profile?.preferred_internship_domain || 'Engineering';
  if (domainEl) domainEl.textContent = domain;

  if (initialsEl) {
    const initials = fullName
      .split(' ')
      .map(n => n[0])
      .join('')
      .substring(0, 2)
      .toUpperCase();
    initialsEl.textContent = initials || 'ST';
  }
}

// =============================================================================
// 2. Setup Event Listeners
// =============================================================================
function setupEventListeners() {
  // Refresh button
  const refreshBtn = document.getElementById('refreshBtn');
  if (refreshBtn) {
    refreshBtn.addEventListener('click', async () => {
      refreshBtn.disabled = true;
      refreshBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Refreshing...`;
      await Promise.all([
        loadApplicationStats(),
        loadApplicationCalendar(),
        loadApplications()
      ]);
      refreshBtn.disabled = false;
      refreshBtn.innerHTML = `<i class="bi bi-arrow-repeat me-1"></i> Refresh`;
      showToast('Applications tracker synchronized.');
    });
  }

  // Filter Pills
  const filterPills = document.querySelectorAll('.filter-pill-btn');
  filterPills.forEach(pill => {
    pill.addEventListener('click', () => {
      filterPills.forEach(p => p.classList.remove('active'));
      pill.classList.add('active');
      currentStatusFilter = pill.getAttribute('data-status');
      currentPage = 1;
      loadApplications();
    });
  });

  // Search input with debounce
  const searchInput = document.getElementById('searchApplicationsInput');
  let debounceTimeout = null;
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      clearTimeout(debounceTimeout);
      debounceTimeout = setTimeout(() => {
        currentSearchTerm = e.target.value.trim();
        currentPage = 1;
        loadApplications();
      }, 300);
    });
  }

  // Pagination Controls
  const prevBtn = document.getElementById('prevPageBtn');
  const nextBtn = document.getElementById('nextPageBtn');
  if (prevBtn) {
    prevBtn.addEventListener('click', () => {
      if (currentPage > 1) {
        currentPage--;
        loadApplications();
      }
    });
  }
  if (nextBtn) {
    nextBtn.addEventListener('click', () => {
      if (currentPage < totalPages) {
        currentPage++;
        loadApplications();
      }
    });
  }

  // Add Application Form
  const addForm = document.getElementById('addApplicationForm');
  if (addForm) {
    addForm.addEventListener('submit', handleAddApplication);
  }

  // Update Status Form
  const updateForm = document.getElementById('updateStatusForm');
  if (updateForm) {
    updateForm.addEventListener('submit', handleUpdateApplication);
  }

  // Confirm Delete
  const confirmDeleteBtn = document.getElementById('confirmDeleteBtn');
  if (confirmDeleteBtn) {
    confirmDeleteBtn.addEventListener('click', handleDeleteApplication);
  }
}

// =============================================================================
// 3. Load Available Internships for Selection
// =============================================================================
async function loadAvailableInternships() {
  try {
    const res = await fetch('/api/internships', { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    const select = document.getElementById('addAppInternshipSelect');
    if (!select) return;

    select.innerHTML = '<option value="">-- Choose an Internship --</option>';
    const internships = data.internships || data || [];

    internships.forEach(item => {
      const opt = document.createElement('option');
      opt.value = item.id;
      opt.textContent = `${item.title} — ${item.company} (${item.location || 'Remote'})`;
      select.appendChild(opt);
    });
  } catch (err) {
    console.error('Failed to load internships for dropdown:', err);
  }
}

// =============================================================================
// 4. Load Application Statistics & Charts
// =============================================================================
async function loadApplicationStats() {
  try {
    const res = await fetch('/api/applications/stats', { credentials: 'include' });
    if (!res.ok) return;
    const json = await res.json();
    if (!json.success || !json.stats) return;

    const stats = json.stats;

    // Update banner metrics
    setElementText('statBannerTotal', stats.total_tracked || 0);
    setElementText('statBannerInterviews', stats.total_interviews || 0);
    setElementText('statBannerOffers', stats.total_selected || 0);

    // Update individual metric cards
    setElementText('statSaved', stats.total_saved || 0);
    setElementText('statApplied', stats.total_applied || 0);
    setElementText('statAssessment', stats.interviews_scheduled ? Math.max(0, stats.total_applied - stats.total_interviews - stats.total_selected) : 0);
    setElementText('statInterviews', stats.total_interviews || 0);
    setElementText('statSelected', stats.total_selected || 0);
    setElementText('statRejected', stats.total_rejected || 0);

    // Filter pill count
    setElementText('countAll', stats.total_tracked || 0);

    // Render Charts
    renderStatusDistributionChart(stats.status_distribution_chart);
    renderMonthlyActivityChart(stats.monthly_activity_chart);

  } catch (err) {
    console.error('Failed to fetch stats:', err);
  }
}

function renderStatusDistributionChart(chartData) {
  const canvas = document.getElementById('appStatusDistributionChart');
  if (!canvas || !chartData) return;

  if (charts.statusDistribution) {
    charts.statusDistribution.destroy();
  }

  const palette = {
    'Saved': '#94a3b8',
    'Applied': '#3b82f6',
    'Assessment': '#8b5cf6',
    'Interview Scheduled': '#f59e0b',
    'Interview Completed': '#06b6d4',
    'Selected': '#10b981',
    'Rejected': '#f43f5e',
    'Withdrawn': '#6b7280'
  };

  const colors = chartData.labels.map(l => palette[l] || '#1d4ed8');

  charts.statusDistribution = new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels: chartData.labels,
      datasets: [{
        data: chartData.data,
        backgroundColor: colors,
        borderWidth: 2,
        borderColor: '#ffffff'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'right',
          labels: {
            boxWidth: 12,
            font: { size: 11, family: 'Plus Jakarta Sans' }
          }
        }
      },
      cutout: '65%'
    }
  });
}

function renderMonthlyActivityChart(chartData) {
  const canvas = document.getElementById('monthlyActivityChart');
  if (!canvas || !chartData) return;

  if (charts.monthlyActivity) {
    charts.monthlyActivity.destroy();
  }

  charts.monthlyActivity = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: chartData.labels,
      datasets: [{
        label: 'Applications',
        data: chartData.data,
        backgroundColor: 'rgba(29, 78, 216, 0.75)',
        hoverBackgroundColor: '#1d4ed8',
        borderRadius: 6
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false }
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: { stepSize: 1, precision: 0 }
        },
        x: {
          grid: { display: false }
        }
      }
    }
  });
}

// =============================================================================
// 5. Load Interview Calendar & Upcoming Events
// =============================================================================
async function loadApplicationCalendar() {
  try {
    const res = await fetch('/api/applications/calendar', { credentials: 'include' });
    if (!res.ok) return;
    const json = await res.json();
    if (!json.success || !json.calendar) return;

    const calendar = json.calendar;
    const upcoming = calendar.upcoming_interviews || [];
    const past = calendar.past_interviews || [];
    const deadlines = calendar.application_deadlines || [];

    const badge = document.getElementById('badgeUpcomingCount');
    if (badge) badge.textContent = `${upcoming.length} Upcoming`;

    const container = document.getElementById('calendarEventsList');
    const emptyState = document.getElementById('calendarEmptyState');
    if (!container) return;

    const allEvents = [
      ...upcoming.map(e => ({ ...e, eventType: 'upcoming' })),
      ...deadlines.slice(0, 3).map(d => ({ ...d, eventType: 'deadline' })),
      ...past.slice(0, 2).map(p => ({ ...p, eventType: 'past' }))
    ];

    if (!allEvents.length) {
      if (emptyState) emptyState.classList.remove('d-none');
      container.innerHTML = '';
      return;
    }

    if (emptyState) emptyState.classList.add('d-none');

    container.innerHTML = allEvents.map(event => {
      let icon = 'bi-calendar-event';
      let title = event.title;
      let dateStr = '';
      let badgeClass = 'bg-primary';

      if (event.eventType === 'upcoming') {
        icon = 'bi-clock-fill text-warning';
        badgeClass = 'bg-warning text-dark';
        dateStr = formatDateTime(event.interview_date);
      } else if (event.eventType === 'deadline') {
        icon = 'bi-exclamation-circle text-danger';
        badgeClass = 'bg-danger';
        dateStr = `Deadline: ${formatDate(event.deadline)}`;
      } else {
        icon = 'bi-check2-circle text-muted';
        badgeClass = 'bg-secondary';
        dateStr = `Completed: ${formatDate(event.interview_date)}`;
      }

      return `
        <div class="app-calendar-item ${event.eventType}">
          <div class="d-flex align-items-center justify-content-between mb-1">
            <span class="fw-bold small text-truncate" style="max-width: 190px;">
              <i class="bi ${icon} me-1"></i> ${event.company}
            </span>
            <span class="badge ${badgeClass} small" style="font-size: 0.65rem;">
              ${event.eventType.toUpperCase()}
            </span>
          </div>
          <div class="small text-muted text-truncate">${event.title}</div>
          <div class="small fw-semibold mt-1" style="font-size: 0.72rem; color: #475569;">
            <i class="bi bi-calendar3 me-1"></i> ${dateStr}
          </div>
        </div>
      `;
    }).join('');

  } catch (err) {
    console.error('Failed to load calendar:', err);
  }
}

// =============================================================================
// 6. Load & Render Applications List
// =============================================================================
async function loadApplications() {
  const spinner = document.getElementById('applicationsLoadingSpinner');
  const emptyState = document.getElementById('emptyApplicationsState');
  const container = document.getElementById('applicationsListContainer');

  if (spinner) spinner.classList.remove('d-none');
  if (emptyState) emptyState.classList.add('d-none');
  if (container) container.classList.add('d-none');

  try {
    const url = new URL('/api/applications', credentialsOrigin());
    url.searchParams.append('status', currentStatusFilter);
    if (currentSearchTerm) url.searchParams.append('search', currentSearchTerm);
    url.searchParams.append('page', currentPage);
    url.searchParams.append('per_page', 8);

    const res = await fetch(url.toString(), { credentials: 'include' });
    if (!res.ok) throw new Error('API returned ' + res.status);

    const data = await res.json();
    if (spinner) spinner.classList.add('d-none');

    if (!data.success || !data.applications || data.applications.length === 0) {
      if (emptyState) emptyState.classList.remove('d-none');
      updatePagination(0, 0, 1, 1);
      return;
    }

    if (container) {
      container.classList.remove('d-none');
      container.innerHTML = renderApplicationsHtml(data.applications);
    }

    updatePagination(data.total, data.applications.length, data.page, data.pages);

  } catch (err) {
    console.error('Failed to load applications:', err);
    if (spinner) spinner.classList.add('d-none');
    if (emptyState) emptyState.classList.remove('d-none');
  }
}

function renderApplicationsHtml(apps) {
  return apps.map(app => {
    const intern = app.internship || {};
    const status = app.status;
    const stageIndex = app.stage_index || 1;

    const statusBadgeClass = getStatusBadgeClass(status);
    const dateFormatted = app.application_date ? formatDate(app.application_date) : 'Not submitted';
    const interviewFormatted = app.interview_date ? formatDateTime(app.interview_date) : null;

    // Build Stage Progression Dots
    const stages = [
      { name: 'Saved', idx: 1 },
      { name: 'Applied', idx: 2 },
      { name: 'Assessment', idx: 3 },
      { name: 'Interview', idx: 4 },
      { name: status === 'Rejected' ? 'Rejected' : 'Offer', idx: 5 }
    ];

    const stagesHtml = stages.map(s => {
      let stateClass = '';
      let icon = s.idx;
      if (status === 'Rejected' && s.idx === 5) {
        stateClass = 'failed';
        icon = '<i class="bi bi-x-lg"></i>';
      } else if (stageIndex > s.idx || (stageIndex === 5 && s.idx === 5 && status === 'Selected')) {
        stateClass = 'completed';
        icon = '<i class="bi bi-check"></i>';
      } else if (stageIndex === s.idx) {
        stateClass = 'active';
        icon = '<i class="bi bi-record-circle"></i>';
      }

      return `
        <div class="stage-step ${stateClass}">
          <div class="stage-circle">${icon}</div>
          <span class="stage-label">${s.name}</span>
        </div>
      `;
    }).join('');

    return `
      <div class="p-4 border-bottom app-table-row">
        <div class="d-flex flex-wrap align-items-start justify-content-between gap-3 mb-2">
          <div>
            <div class="d-flex align-items-center gap-2 mb-1">
              <h5 class="fw-bold mb-0 text-primary">${intern.title || 'Internship Position'}</h5>
              <span class="status-pill ${statusBadgeClass}">
                <i class="bi ${getStatusIcon(status)}"></i> ${status}
              </span>
            </div>
            <div class="text-muted small d-flex flex-wrap align-items-center gap-3">
              <span><i class="bi bi-building"></i> <strong>${intern.company || 'Company'}</strong></span>
              <span><i class="bi bi-geo-alt"></i> ${intern.location || 'Remote'}</span>
              <span><i class="bi bi-briefcase"></i> ${intern.internship_type || 'Full-time'}</span>
              <span><i class="bi bi-cash-stack"></i> ${intern.stipend || 'Competitive'}</span>
            </div>
          </div>

          <div class="d-flex align-items-center gap-2">
            <button class="btn btn-sm btn-outline-custom" onclick="openViewModal(${app.id})">
              <i class="bi bi-eye me-1"></i> Details
            </button>
            <button class="btn btn-sm btn-primary-custom" onclick="openUpdateModal(${app.id}, '${escapeQuote(intern.title)}', '${escapeQuote(intern.company)}', '${status}', '${app.interview_date || ''}', '${escapeQuote(app.notes || '')}', '${escapeQuote(app.interview_feedback || '')}')">
              <i class="bi bi-pencil-square me-1"></i> Update
            </button>
            <button class="btn btn-sm btn-outline-danger" onclick="confirmDeleteApp(${app.id})">
              <i class="bi bi-trash"></i>
            </button>
          </div>
        </div>

        <!-- Stage Progression Tracker -->
        <div class="stage-tracker">
          ${stagesHtml}
        </div>

        <!-- Metadata & Notes Footer -->
        <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 pt-2 text-muted small" style="font-size: 0.78rem;">
          <div class="d-flex align-items-center gap-3">
            <span><i class="bi bi-calendar-check me-1"></i> Applied: <strong>${dateFormatted}</strong></span>
            ${interviewFormatted ? `<span class="text-warning fw-bold"><i class="bi bi-clock me-1"></i> Interview: ${interviewFormatted}</span>` : ''}
          </div>
          ${app.notes ? `
            <div class="text-truncate" style="max-width: 320px;" title="${escapeQuote(app.notes)}">
              <i class="bi bi-sticky me-1 text-primary"></i> <em>${app.notes}</em>
            </div>
          ` : ''}
        </div>
      </div>
    `;
  }).join('');
}

// =============================================================================
// 7. Modals: Add, Update, View, Delete
// =============================================================================
async function handleAddApplication(e) {
  e.preventDefault();
  const internshipId = document.getElementById('addAppInternshipSelect').value;
  const status = document.getElementById('addAppStatusSelect').value;
  const appDate = document.getElementById('addAppDate').value;
  const interviewDate = document.getElementById('addAppInterviewDate').value;
  const notes = document.getElementById('addAppNotes').value;

  if (!internshipId) {
    showToast('Please select an internship to track.', true);
    return;
  }

  const btn = document.getElementById('submitAddAppBtn');
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Saving...`;

  try {
    const payload = {
      internship_id: parseInt(internshipId, 10),
      status: status,
      application_date: appDate ? new Date(appDate).toISOString() : null,
      interview_date: interviewDate ? new Date(interviewDate).toISOString() : null,
      notes: notes
    };

    const res = await fetch('/api/applications', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify(payload)
    });

    const json = await res.json();
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-check2-circle me-1"></i> Save to Pipeline`;

    if (json.success) {
      showToast(json.message || 'Application added to tracker!');
      // Close modal
      const modalEl = document.getElementById('addAppModal');
      const modal = bootstrap.Modal.getInstance(modalEl);
      if (modal) modal.hide();
      document.getElementById('addApplicationForm').reset();

      // Refresh data
      await Promise.all([
        loadApplicationStats(),
        loadApplicationCalendar(),
        loadApplications()
      ]);
    } else {
      showToast(json.error || 'Failed to save application', true);
    }
  } catch (err) {
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-check2-circle me-1"></i> Save to Pipeline`;
    console.error('Error adding application:', err);
    showToast('Network error while saving application.', true);
  }
}

function openUpdateModal(id, title, company, status, interviewDateStr, notes, feedback) {
  document.getElementById('updateAppId').value = id;
  document.getElementById('updateModalRole').textContent = title || 'Role';
  document.getElementById('updateModalCompany').textContent = company || 'Company';
  document.getElementById('updateStatusSelect').value = status || 'Applied';

  if (interviewDateStr) {
    try {
      const d = new Date(interviewDateStr);
      const tzOffset = d.getTimezoneOffset() * 60000;
      const localISOTime = (new Date(d.getTime() - tzOffset)).toISOString().slice(0, 16);
      document.getElementById('updateInterviewDate').value = localISOTime;
    } catch {
      document.getElementById('updateInterviewDate').value = '';
    }
  } else {
    document.getElementById('updateInterviewDate').value = '';
  }

  document.getElementById('updateNotes').value = notes || '';
  document.getElementById('updateFeedback').value = feedback || '';

  const modal = new bootstrap.Modal(document.getElementById('updateStatusModal'));
  modal.show();
}

async function handleUpdateApplication(e) {
  e.preventDefault();
  const id = document.getElementById('updateAppId').value;
  const status = document.getElementById('updateStatusSelect').value;
  const interviewDate = document.getElementById('updateInterviewDate').value;
  const notes = document.getElementById('updateNotes').value;
  const feedback = document.getElementById('updateFeedback').value;

  const btn = document.getElementById('submitUpdateAppBtn');
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Updating...`;

  try {
    const payload = {
      status: status,
      interview_date: interviewDate ? new Date(interviewDate).toISOString() : null,
      notes: notes,
      interview_feedback: feedback
    };

    const res = await fetch(`/api/applications/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify(payload)
    });

    const json = await res.json();
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-save me-1"></i> Update Pipeline`;

    if (json.success) {
      showToast('Application status updated successfully.');
      const modalEl = document.getElementById('updateStatusModal');
      const modal = bootstrap.Modal.getInstance(modalEl);
      if (modal) modal.hide();

      await Promise.all([
        loadApplicationStats(),
        loadApplicationCalendar(),
        loadApplications()
      ]);
    } else {
      showToast(json.error || 'Failed to update application', true);
    }
  } catch (err) {
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-save me-1"></i> Update Pipeline`;
    console.error('Error updating application:', err);
    showToast('Network error while updating application.', true);
  }
}

async function openViewModal(id) {
  const body = document.getElementById('viewAppModalBody');
  body.innerHTML = `<div class="text-center py-4"><div class="spinner-border text-primary" role="status"></div></div>`;

  const modal = new bootstrap.Modal(document.getElementById('viewAppModal'));
  modal.show();

  try {
    const res = await fetch(`/api/applications/${id}`, { credentials: 'include' });
    const json = await res.json();

    if (!json.success || !json.application) {
      body.innerHTML = `<div class="alert alert-danger">Failed to load application details.</div>`;
      return;
    }

    const app = json.application;
    const intern = app.internship || {};

    // Wire edit and delete buttons
    document.getElementById('viewModalDeleteBtn').onclick = () => {
      modal.hide();
      confirmDeleteApp(app.id);
    };
    document.getElementById('viewModalEditBtn').onclick = () => {
      modal.hide();
      openUpdateModal(app.id, intern.title, intern.company, app.status, app.interview_date, app.notes, app.interview_feedback);
    };

    body.innerHTML = `
      <div class="p-3 bg-light rounded-3 mb-3 border">
        <div class="d-flex align-items-center justify-content-between mb-2">
          <h4 class="fw-bold text-primary mb-0">${intern.title || 'Internship'}</h4>
          <span class="status-pill ${getStatusBadgeClass(app.status)}">${app.status}</span>
        </div>
        <div class="text-muted d-flex flex-wrap gap-3 small">
          <span><i class="bi bi-building"></i> <strong>${intern.company || 'Company'}</strong></span>
          <span><i class="bi bi-geo-alt"></i> ${intern.location || 'Remote'}</span>
          <span><i class="bi bi-cash-stack"></i> ${intern.stipend || 'Competitive'}</span>
          <span><i class="bi bi-calendar-event"></i> Tracked Since: ${formatDate(app.created_at)}</span>
        </div>
      </div>

      <div class="row g-3 mb-3">
        <div class="col-md-6">
          <div class="p-3 border rounded-3 h-100">
            <h6 class="fw-bold mb-2"><i class="bi bi-calendar-check text-primary me-1"></i> Application Details</h6>
            <div class="small mb-1"><strong>Submitted:</strong> ${app.application_date ? formatDate(app.application_date) : 'Not submitted yet (Saved)'}</div>
            <div class="small mb-1"><strong>Scheduled Interview:</strong> ${app.interview_date ? formatDateTime(app.interview_date) : 'None scheduled'}</div>
            <div class="small"><strong>Current Stage:</strong> Step ${app.stage_index || 1} of 5</div>
          </div>
        </div>
        <div class="col-md-6">
          <div class="p-3 border rounded-3 h-100">
            <h6 class="fw-bold mb-2"><i class="bi bi-chat-square-dots text-primary me-1"></i> Interview & Feedback</h6>
            <p class="small text-muted mb-0">${app.interview_feedback || 'No interview feedback recorded yet.'}</p>
          </div>
        </div>
      </div>

      <div class="p-3 border rounded-3 mb-3">
        <h6 class="fw-bold mb-2"><i class="bi bi-journal-text text-primary me-1"></i> Candidate Notes & Preparation Strategy</h6>
        <p class="small text-muted mb-0">${app.notes || 'No specific notes added for this application.'}</p>
      </div>

      ${intern.description ? `
        <div class="p-3 border rounded-3">
          <h6 class="fw-bold mb-1"><i class="bi bi-info-circle text-primary me-1"></i> Internship Description</h6>
          <p class="small text-muted mb-0" style="max-height: 120px; overflow-y: auto;">${intern.description}</p>
        </div>
      ` : ''}
    `;

  } catch (err) {
    console.error('Failed to load application detail:', err);
    body.innerHTML = `<div class="alert alert-danger">Error loading application details.</div>`;
  }
}

function confirmDeleteApp(id) {
  appToDeleteId = id;
  const modal = new bootstrap.Modal(document.getElementById('deleteConfirmModal'));
  modal.show();
}

async function handleDeleteApplication() {
  if (!appToDeleteId) return;
  const btn = document.getElementById('confirmDeleteBtn');
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm"></span>`;

  try {
    const res = await fetch(`/api/applications/${appToDeleteId}`, {
      method: 'DELETE',
      credentials: 'include'
    });
    const json = await res.json();

    btn.disabled = false;
    btn.textContent = 'Delete';

    const modalEl = document.getElementById('deleteConfirmModal');
    const modal = bootstrap.Modal.getInstance(modalEl);
    if (modal) modal.hide();

    if (json.success) {
      showToast('Application deleted successfully.');
      appToDeleteId = null;
      await Promise.all([
        loadApplicationStats(),
        loadApplicationCalendar(),
        loadApplications()
      ]);
    } else {
      showToast(json.error || 'Failed to delete application', true);
    }
  } catch (err) {
    btn.disabled = false;
    btn.textContent = 'Delete';
    console.error('Delete error:', err);
    showToast('Failed to delete application.', true);
  }
}

// =============================================================================
// 8. Utility & Helper Functions
// =============================================================================
function updatePagination(total, count, page, pages) {
  currentPage = page;
  totalPages = pages || 1;

  const info = document.getElementById('paginationInfo');
  if (info) {
    info.textContent = total > 0 ? `Showing page ${page} of ${totalPages} (${total} total)` : 'Showing 0 of 0 applications';
  }

  const prevBtn = document.getElementById('prevPageBtn');
  const nextBtn = document.getElementById('nextPageBtn');
  if (prevBtn) prevBtn.disabled = page <= 1;
  if (nextBtn) nextBtn.disabled = page >= totalPages;
}

function getStatusBadgeClass(status) {
  switch (status) {
    case 'Saved': return 'status-pill-saved';
    case 'Applied': return 'status-pill-applied';
    case 'Assessment': return 'status-pill-assessment';
    case 'Interview Scheduled':
    case 'Interview Completed': return 'status-pill-interview';
    case 'Selected': return 'status-pill-selected';
    case 'Rejected': return 'status-pill-rejected';
    case 'Withdrawn': return 'status-pill-withdrawn';
    default: return 'status-pill-applied';
  }
}

function getStatusIcon(status) {
  switch (status) {
    case 'Saved': return 'bi-bookmark';
    case 'Applied': return 'bi-send';
    case 'Assessment': return 'bi-code-slash';
    case 'Interview Scheduled':
    case 'Interview Completed': return 'bi-calendar-event';
    case 'Selected': return 'bi-check-circle-fill';
    case 'Rejected': return 'bi-x-circle';
    case 'Withdrawn': return 'bi-dash-circle';
    default: return 'bi-check2';
  }
}

function formatDate(isoStr) {
  if (!isoStr) return '';
  try {
    const d = new Date(isoStr);
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  } catch {
    return isoStr;
  }
}

function formatDateTime(isoStr) {
  if (!isoStr) return '';
  try {
    const d = new Date(isoStr);
    return d.toLocaleDateString('en-US', {
      month: 'short', day: 'numeric', year: 'numeric',
      hour: 'numeric', minute: '2-digit'
    });
  } catch {
    return isoStr;
  }
}

function setElementText(id, text) {
  const el = document.getElementById(id);
  if (el) el.textContent = text;
}

function showToast(message, isError = false) {
  const alert = document.getElementById('statusAlert');
  if (!alert) return;

  alert.className = `alert ${isError ? 'alert-danger' : 'alert-success'} py-2 px-3 rounded-3 small mb-3`;
  alert.innerHTML = `<i class="bi ${isError ? 'bi-exclamation-triangle-fill' : 'bi-check-circle-fill'} me-2"></i> ${message}`;
  alert.classList.remove('d-none');

  setTimeout(() => {
    alert.classList.add('d-none');
  }, 4000);
}

function escapeQuote(str) {
  if (!str) return '';
  return String(str)
    .replace(/\\/g, '\\\\')
    .replace(/'/g, "\\'")
    .replace(/"/g, '&quot;')
    .replace(/\n/g, ' ');
}

function credentialsOrigin() {
  return window.location.origin;
}
