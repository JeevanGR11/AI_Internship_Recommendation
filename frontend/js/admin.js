/**
 * InternAI - Administrator Control Center JavaScript
 * Handles administrative authentication checks, dashboard analytics,
 * Chart.js visualizations, internship CRUD, student management,
 * skills catalog maintenance, and platform audit feeds.
 */

// =============================================================================
// Global State & Chart Handles
// =============================================================================
let currentAdminUser = null;

let charts = {
  domain: null,
  workMode: null,
  topSkills: null,
  registration: null
};

let internshipsState = {
  page: 1,
  perPage: 10,
  search: '',
  domain: '',
  workMode: '',
  isActive: ''
};

let studentsState = {
  page: 1,
  perPage: 10,
  search: '',
  isActive: ''
};

let skillsState = {
  page: 1,
  perPage: 15,
  search: '',
  category: ''
};

let deleteTarget = {
  type: null, // 'internship' or 'skill'
  id: null
};

// Bootstrap Modal Instances
let internshipModal = null;
let deleteConfirmModal = null;
let studentDetailModal = null;
let skillModal = null;

// =============================================================================
// Document Initialization
// =============================================================================
document.addEventListener('DOMContentLoaded', async () => {
  // Initialize Bootstrap modal objects
  const imEl = document.getElementById('internshipModal');
  if (imEl) internshipModal = new bootstrap.Modal(imEl);

  const dmEl = document.getElementById('deleteConfirmModal');
  if (dmEl) deleteConfirmModal = new bootstrap.Modal(dmEl);

  const smEl = document.getElementById('studentDetailModal');
  if (smEl) studentDetailModal = new bootstrap.Modal(smEl);

  const skEl = document.getElementById('skillModal');
  if (skEl) skillModal = new bootstrap.Modal(skEl);

  // Setup delete confirmation listener
  const btnConfirmDel = document.getElementById('btnConfirmDelete');
  if (btnConfirmDel) {
    btnConfirmDel.addEventListener('click', executeDeletion);
  }

  // Setup Sidebar Toggle for responsive viewports
  const sidebarToggle = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener('click', () => {
      sidebar.classList.toggle('show');
    });
  }

  // Setup input listeners for debounced search
  setupSearchListeners();

  // 1. Verify Admin Authentication Guard
  const authenticated = await checkAdminAuth();
  if (!authenticated) return;

  // 2. Load Dashboard Overview
  await loadDashboardOverview();
});

// =============================================================================
// 1. Admin Authentication Guard
// =============================================================================
async function checkAdminAuth() {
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

    // Role check: Only administrators permitted
    if (data.user.role !== 'admin') {
      alert('Access Denied. Administrator privileges are required to view this portal. Redirecting to student dashboard...');
      window.location.href = 'dashboard.html';
      return false;
    }

    currentAdminUser = data.user;
    updateAdminUserDisplay(data.user);
    return true;
  } catch (err) {
    console.error('Error verifying administrator session:', err);
    window.location.href = 'login.html';
    return false;
  }
}

function updateAdminUserDisplay(user) {
  const nameEl = document.getElementById('adminName');
  const roleEl = document.getElementById('adminRole');
  const avatarEl = document.getElementById('adminAvatar');

  if (nameEl) nameEl.textContent = user.full_name || 'Administrator';
  if (roleEl) roleEl.textContent = `Super Admin (${user.email})`;
  if (avatarEl) {
    const initials = (user.full_name || 'Admin')
      .split(' ')
      .map(w => w[0])
      .join('')
      .substring(0, 2)
      .toUpperCase();
    avatarEl.textContent = initials || 'AD';
  }
}

async function handleLogout() {
  try {
    await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
  } catch (err) {
    console.error('Logout error:', err);
  } finally {
    window.location.href = 'login.html';
  }
}

// =============================================================================
// 2. Navigation & Section Switching
// =============================================================================
function showAdminSection(sectionName) {
  const sections = ['overview', 'internships', 'students', 'skills', 'activity', 'announcements'];
  const titles = {
    overview: 'Admin Control Center & Analytics',
    internships: 'Manage Internship Postings',
    students: 'Student Directory & Accounts',
    skills: 'Technical Skills Taxonomy',
    activity: 'Platform Activity Audit Feed',
    announcements: 'Broadcast Announcements & Notifications'
  };

  sections.forEach(s => {
    const el = document.getElementById(`section-${s}`);
    const navEl = document.getElementById(`nav-${s === 'overview' ? 'dash' : s}`);
    if (el) el.classList.toggle('d-none', s !== sectionName);
    if (navEl) navEl.classList.toggle('active', s !== sectionName ? false : true);
  });

  const pageTitle = document.getElementById('pageTitle');
  if (pageTitle && titles[sectionName]) {
    pageTitle.textContent = titles[sectionName];
  }

  // Load section-specific data on switch
  if (sectionName === 'overview') {
    loadDashboardOverview();
  } else if (sectionName === 'internships') {
    loadInternships();
  } else if (sectionName === 'students') {
    loadStudents();
  } else if (sectionName === 'skills') {
    loadSkills();
  } else if (sectionName === 'activity') {
    loadPlatformActivity();
  } else if (sectionName === 'announcements') {
    loadAnnouncements();
  }

  // Close mobile sidebar if open
  const sidebar = document.getElementById('sidebar');
  if (sidebar && sidebar.classList.contains('show')) {
    sidebar.classList.remove('show');
  }
}

// =============================================================================
// 3. Dashboard Overview & Chart.js Visualizations
// =============================================================================
async function loadDashboardOverview() {
  await Promise.all([
    fetchDashboardStats(),
    fetchDashboardCharts()
  ]);
}

async function fetchDashboardStats() {
  try {
    const res = await fetch('/api/admin/dashboard/stats', { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.success || !data.stats) return;

    const s = data.stats;
    const setText = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = Number(val || 0).toLocaleString();
    };

    setText('stat-total-students', s.total_students);
    setText('stat-active-internships', s.active_internships);
    setText('stat-total-recommendations', s.total_recommendations);
    setText('stat-total-skill-gaps', s.total_skill_gaps);
    setText('stat-total-internships', s.total_internships);
    setText('stat-expired-internships', s.expired_internships);
    setText('stat-total-roadmaps', s.total_roadmaps);
    setText('stat-total-skills', s.total_skills);
    setText('stat-total-applications', s.total_applications);
  } catch (err) {
    console.error('Error fetching dashboard stats:', err);
  }
}

async function fetchDashboardCharts() {
  try {
    const res = await fetch('/api/admin/dashboard/charts', { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.success || !data.charts) return;

    renderDomainChart(data.charts.domain_chart);
    renderWorkModeChart(data.charts.work_mode_chart);
    renderTopSkillsChart(data.charts.top_skills_chart);
    renderRegistrationChart(data.charts.registration_chart);
  } catch (err) {
    console.error('Error fetching dashboard charts:', err);
  }
}

function renderDomainChart(chartData) {
  const canvas = document.getElementById('domainDistributionChart');
  if (!canvas) return;

  if (charts.domain) {
    charts.domain.destroy();
  }

  const labels = chartData.labels.length > 0 ? chartData.labels : ['Software Dev', 'Data Science', 'Machine Learning'];
  const values = chartData.data.length > 0 ? chartData.data : [10, 6, 8];

  const palette = ['#1d4ed8', '#3b82f6', '#06b6d4', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#64748b'];

  charts.domain = new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data: values,
        backgroundColor: palette.slice(0, labels.length),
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
            font: { family: 'Plus Jakarta Sans', size: 12 },
            boxWidth: 12,
            padding: 12
          }
        }
      },
      cutout: '65%'
    }
  });
}

function renderWorkModeChart(chartData) {
  const canvas = document.getElementById('workModeChart');
  if (!canvas) return;

  if (charts.workMode) {
    charts.workMode.destroy();
  }

  const labels = chartData.labels.length > 0 ? chartData.labels : ['Remote', 'Hybrid', 'On-site'];
  const values = chartData.data.length > 0 ? chartData.data : [15, 6, 3];

  charts.workMode = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Internship Count',
        data: values,
        backgroundColor: ['#1d4ed8', '#3b82f6', '#93c5fd'],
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
          ticks: { precision: 0, font: { family: 'Plus Jakarta Sans' } },
          grid: { color: '#f1f5f9' }
        },
        x: {
          ticks: { font: { family: 'Plus Jakarta Sans' } },
          grid: { display: false }
        }
      }
    }
  });
}

function renderTopSkillsChart(chartData) {
  const canvas = document.getElementById('topSkillsChart');
  if (!canvas) return;

  if (charts.topSkills) {
    charts.topSkills.destroy();
  }

  const labels = chartData.labels.length > 0 ? chartData.labels : ['Python', 'SQL', 'React.js', 'Pandas'];
  const values = chartData.data.length > 0 ? chartData.data : [12, 10, 8, 7];

  charts.topSkills = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Internships Demanding Skill',
        data: values,
        backgroundColor: '#1d4ed8',
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false }
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: { precision: 0, font: { family: 'Plus Jakarta Sans' } },
          grid: { color: '#f1f5f9' }
        },
        y: {
          ticks: { font: { family: 'Plus Jakarta Sans' } },
          grid: { display: false }
        }
      }
    }
  });
}

function renderRegistrationChart(chartData) {
  const canvas = document.getElementById('registrationTrendChart');
  if (!canvas) return;

  if (charts.registration) {
    charts.registration.destroy();
  }

  const labels = chartData.labels.length > 0 ? chartData.labels : ['Cohort Initial', 'Current Week'];
  const values = chartData.data.length > 0 ? chartData.data : [1, 5];

  charts.registration = new Chart(canvas, {
    type: 'line',
    data: {
      labels: labels,
      datasets: [{
        label: 'Registrations',
        data: values,
        borderColor: '#10b981',
        backgroundColor: 'rgba(16, 185, 129, 0.1)',
        tension: 0.35,
        fill: true,
        pointBackgroundColor: '#10b981',
        pointRadius: 4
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
          ticks: { precision: 0, font: { family: 'Plus Jakarta Sans' } },
          grid: { color: '#f1f5f9' }
        },
        x: {
          ticks: { font: { family: 'Plus Jakarta Sans' } },
          grid: { display: false }
        }
      }
    }
  });
}

// =============================================================================
// 4. Internship Management CRUD
// =============================================================================
async function loadInternships() {
  const tbody = document.getElementById('internshipsTableBody');
  if (!tbody) return;

  tbody.innerHTML = `
    <tr>
      <td colspan="8" class="text-center py-4 text-muted">
        <div class="spinner-border spinner-border-sm text-primary me-2"></div>
        Fetching internship records...
      </td>
    </tr>
  `;

  try {
    const params = new URLSearchParams({
      page: internshipsState.page,
      per_page: internshipsState.perPage,
      search: internshipsState.search,
      domain: internshipsState.domain,
      work_mode: internshipsState.workMode
    });
    if (internshipsState.isActive !== '') {
      params.append('is_active', internshipsState.isActive);
    }

    const res = await fetch(`/api/admin/internships?${params.toString()}`, { credentials: 'include' });
    const data = await res.json();

    if (!data.success || !data.internships) {
      tbody.innerHTML = `<tr><td colspan="8" class="text-center py-4 text-danger">${data.error || 'Failed to load internships'}</td></tr>`;
      return;
    }

    if (data.internships.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" class="text-center py-4 text-muted">No internship opportunities found matching current filters.</td></tr>`;
      updatePagination('internships', 0, 1, 10);
      return;
    }

    tbody.innerHTML = data.internships.map(i => {
      const reqSkills = (i.mandatory_skills || []).map(s => `<span class="skill-tag-badge skill-tag-req">${s}</span>`).join('');
      const prefSkills = (i.preferred_skills || []).map(s => `<span class="skill-tag-badge skill-tag-pref">${s}</span>`).join('');
      const statusPill = i.is_active 
        ? `<span class="status-badge-active"><i class="bi bi-check-circle-fill me-1"></i>Active</span>`
        : `<span class="status-badge-inactive"><i class="bi bi-x-circle-fill me-1"></i>Inactive</span>`;

      return `
        <tr>
          <td class="text-muted small fw-bold">#${i.id}</td>
          <td>
            <div class="fw-bold text-dark">${escapeHtml(i.title)}</div>
            <div class="small text-muted">${escapeHtml(i.company)}</div>
          </td>
          <td><span class="badge bg-light text-dark border">${escapeHtml(i.domain || 'Software Dev')}</span></td>
          <td>
            <div class="small fw-semibold">${escapeHtml(i.internship_type || 'Remote')}</div>
            <div class="small text-muted">${escapeHtml(i.location || 'Remote')}</div>
          </td>
          <td>
            <div class="small fw-semibold text-success">${escapeHtml(i.stipend || 'Unpaid')}</div>
            <div class="small text-muted">${escapeHtml(i.duration || 'Flexible')}</div>
          </td>
          <td>
            <div style="max-width: 260px;">
              ${reqSkills || '<span class="text-muted small">None</span>'}
              ${prefSkills}
            </div>
          </td>
          <td>
            <button class="btn btn-link p-0 text-decoration-none" onclick="toggleInternshipStatus(${i.id}, ${i.is_active})">
              ${statusPill}
            </button>
          </td>
          <td class="text-end">
            <div class="btn-group btn-group-sm">
              <button class="btn btn-outline-primary" title="Edit" onclick="openEditInternshipModal(${i.id})">
                <i class="bi bi-pencil-fill"></i>
              </button>
              <button class="btn btn-outline-danger" title="Delete" onclick="confirmDelete('internship', ${i.id}, '${escapeQuotes(i.title)}')">
                <i class="bi bi-trash-fill"></i>
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');

    updatePagination('internships', data.total, data.page, data.per_page, data.pages);
  } catch (err) {
    console.error('Error loading internships:', err);
    tbody.innerHTML = `<tr><td colspan="8" class="text-center py-4 text-danger">Network error connecting to InternAI API.</td></tr>`;
  }
}

function openAddInternshipModal() {
  document.getElementById('internshipForm').reset();
  document.getElementById('internshipFormId').value = '';
  document.getElementById('internshipModalTitle').textContent = 'Add New Internship Opportunity';
  document.getElementById('formInternshipIsActive').checked = true;
  if (internshipModal) internshipModal.show();
}

async function openEditInternshipModal(id) {
  try {
    const res = await fetch(`/api/admin/internships/${id}`, { credentials: 'include' });
    const data = await res.json();
    if (!data.success || !data.internship) {
      alert(data.error || 'Internship not found.');
      return;
    }

    const i = data.internship;
    document.getElementById('internshipFormId').value = i.id;
    document.getElementById('internshipModalTitle').textContent = `Edit Internship: ${i.title}`;
    document.getElementById('formInternshipTitle').value = i.title || '';
    document.getElementById('formInternshipCompany').value = i.company || '';
    document.getElementById('formInternshipDomain').value = i.domain || 'Machine Learning';
    document.getElementById('formInternshipWorkMode').value = i.internship_type || 'Remote';
    document.getElementById('formInternshipLocation').value = i.location || '';
    document.getElementById('formInternshipStipend').value = i.stipend || '';
    document.getElementById('formInternshipDuration').value = i.duration || '';
    document.getElementById('formInternshipDeadline').value = i.application_deadline ? i.application_deadline.split('T')[0] : '';
    document.getElementById('formInternshipRequiredSkills').value = (i.mandatory_skills || []).join(', ');
    document.getElementById('formInternshipPreferredSkills').value = (i.preferred_skills || []).join(', ');
    document.getElementById('formInternshipUrl').value = i.application_url || '';
    document.getElementById('formInternshipDescription').value = i.description || '';
    document.getElementById('formInternshipEligibility').value = i.eligibility_criteria || '';
    document.getElementById('formInternshipEducation').value = i.education_requirements || '';
    document.getElementById('formInternshipIsActive').checked = Boolean(i.is_active);

    if (internshipModal) internshipModal.show();
  } catch (err) {
    console.error('Error fetching internship details:', err);
    alert('Failed to retrieve internship data.');
  }
}

async function submitInternshipForm() {
  const form = document.getElementById('internshipForm');
  if (!form.checkValidity()) {
    form.reportValidity();
    return;
  }

  const id = document.getElementById('internshipFormId').value;
  const isEdit = Boolean(id);

  const payload = {
    title: document.getElementById('formInternshipTitle').value.trim(),
    company: document.getElementById('formInternshipCompany').value.trim(),
    domain: document.getElementById('formInternshipDomain').value,
    internship_type: document.getElementById('formInternshipWorkMode').value,
    location: document.getElementById('formInternshipLocation').value.trim(),
    stipend: document.getElementById('formInternshipStipend').value.trim(),
    duration: document.getElementById('formInternshipDuration').value.trim(),
    application_deadline: document.getElementById('formInternshipDeadline').value || null,
    required_skills: document.getElementById('formInternshipRequiredSkills').value,
    preferred_skills: document.getElementById('formInternshipPreferredSkills').value,
    application_url: document.getElementById('formInternshipUrl').value.trim(),
    description: document.getElementById('formInternshipDescription').value.trim(),
    eligibility_criteria: document.getElementById('formInternshipEligibility').value.trim(),
    education_requirements: document.getElementById('formInternshipEducation').value.trim(),
    is_active: document.getElementById('formInternshipIsActive').checked
  };

  const btn = document.getElementById('btnSaveInternship');
  const originalText = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Saving...`;

  try {
    const url = isEdit ? `/api/admin/internships/${id}` : '/api/admin/internships';
    const method = isEdit ? 'PUT' : 'POST';

    const res = await fetch(url, {
      method: method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      credentials: 'include'
    });

    const data = await res.json();
    if (!data.success) {
      alert(`Error: ${data.error || 'Failed to save internship'}`);
      return;
    }

    if (internshipModal) internshipModal.hide();
    await loadInternships();
    await fetchDashboardStats();
  } catch (err) {
    console.error('Error saving internship:', err);
    alert('Network error while saving internship.');
  } finally {
    btn.disabled = false;
    btn.innerHTML = originalText;
  }
}

async function toggleInternshipStatus(id, currentStatus) {
  try {
    const res = await fetch(`/api/admin/internships/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ is_active: !currentStatus }),
      credentials: 'include'
    });
    const data = await res.json();
    if (data.success) {
      loadInternships();
      fetchDashboardStats();
    } else {
      alert(`Failed to update status: ${data.error}`);
    }
  } catch (err) {
    console.error('Error toggling internship status:', err);
  }
}

// =============================================================================
// 5. Student Accounts Management
// =============================================================================
async function loadStudents() {
  const tbody = document.getElementById('studentsTableBody');
  if (!tbody) return;

  tbody.innerHTML = `
    <tr>
      <td colspan="8" class="text-center py-4 text-muted">
        <div class="spinner-border spinner-border-sm text-primary me-2"></div>
        Fetching student accounts...
      </td>
    </tr>
  `;

  try {
    const params = new URLSearchParams({
      page: studentsState.page,
      per_page: studentsState.perPage,
      search: studentsState.search
    });
    if (studentsState.isActive !== '') {
      params.append('is_active', studentsState.isActive);
    }

    const res = await fetch(`/api/admin/students?${params.toString()}`, { credentials: 'include' });
    const data = await res.json();

    if (!data.success || !data.students) {
      tbody.innerHTML = `<tr><td colspan="8" class="text-center py-4 text-danger">${data.error || 'Failed to load students'}</td></tr>`;
      return;
    }

    if (data.students.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" class="text-center py-4 text-muted">No student records found matching query.</td></tr>`;
      updatePagination('students', 0, 1, 10);
      return;
    }

    tbody.innerHTML = data.students.map(s => {
      const resumeBadge = s.has_resume
        ? `<span class="badge bg-success-subtle text-success border border-success-subtle"><i class="bi bi-file-earmark-check me-1"></i>Parsed</span>`
        : `<span class="badge bg-secondary-subtle text-secondary">None</span>`;

      const statusBadge = s.is_active
        ? `<span class="status-badge-active"><i class="bi bi-check-circle-fill me-1"></i>Active</span>`
        : `<span class="status-badge-inactive"><i class="bi bi-slash-circle me-1"></i>Deactivated</span>`;

      const toggleActionText = s.is_active ? 'Deactivate' : 'Activate';
      const toggleActionClass = s.is_active ? 'text-danger' : 'text-success';

      return `
        <tr>
          <td class="text-muted small fw-bold">#${s.id}</td>
          <td>
            <div class="fw-bold text-dark">${escapeHtml(s.full_name)}</div>
            <div class="small text-muted">${escapeHtml(s.email)} &bull; ${escapeHtml(s.mobile || 'No mobile')}</div>
          </td>
          <td>
            <div class="small fw-semibold">${escapeHtml(s.college || 'University')}</div>
            <div class="small text-muted">${escapeHtml(s.department || '')} (${escapeHtml(s.semester || 'Semester')})</div>
          </td>
          <td>
            <span class="badge bg-primary-subtle text-primary border border-primary-subtle">
              ${s.verified_skills_count} Skills
            </span>
          </td>
          <td>${resumeBadge}</td>
          <td>
            <div class="d-flex align-items-center gap-2">
              <div class="progress flex-grow-1" style="height: 6px; width: 60px;">
                <div class="progress-bar bg-success" style="width: ${Math.round(s.roadmap_progress || 0)}%"></div>
              </div>
              <span class="small fw-bold">${Math.round(s.roadmap_progress || 0)}%</span>
            </div>
          </td>
          <td>${statusBadge}</td>
          <td class="text-end">
            <div class="dropdown">
              <button class="btn btn-sm btn-outline-secondary dropdown-toggle" type="button" data-bs-toggle="dropdown">
                Actions
              </button>
              <ul class="dropdown-menu dropdown-menu-end shadow-sm">
                <li>
                  <button class="dropdown-item" onclick="viewStudentDetail(${s.id})">
                    <i class="bi bi-eye me-2 text-primary"></i> View Full Profile
                  </button>
                </li>
                <li><hr class="dropdown-divider"></li>
                <li>
                  <button class="dropdown-item ${toggleActionClass}" onclick="toggleStudentAccountStatus(${s.id}, ${s.is_active})">
                    <i class="bi ${s.is_active ? 'bi-person-x' : 'bi-person-check'} me-2"></i> ${toggleActionText} Account
                  </button>
                </li>
              </ul>
            </div>
          </td>
        </tr>
      `;
    }).join('');

    updatePagination('students', data.total, data.page, data.per_page, data.pages);
  } catch (err) {
    console.error('Error loading students:', err);
    tbody.innerHTML = `<tr><td colspan="8" class="text-center py-4 text-danger">Error loading students from database.</td></tr>`;
  }
}

async function toggleStudentAccountStatus(studentId, currentStatus) {
  const newStatus = !currentStatus;
  const actionWord = newStatus ? 'activate' : 'deactivate';
  if (!confirm(`Are you sure you want to ${actionWord} access for student account #${studentId}?`)) {
    return;
  }

  try {
    const res = await fetch(`/api/admin/students/${studentId}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ is_active: newStatus }),
      credentials: 'include'
    });
    const data = await res.json();
    if (data.success) {
      loadStudents();
    } else {
      alert(`Error updating account status: ${data.error}`);
    }
  } catch (err) {
    console.error('Error toggling student status:', err);
  }
}

async function viewStudentDetail(studentId) {
  const modalBody = document.getElementById('studentDetailModalBody');
  if (!modalBody) return;

  modalBody.innerHTML = `
    <div class="text-center py-4">
      <div class="spinner-border text-primary me-2"></div>
      Loading student information...
    </div>
  `;
  if (studentDetailModal) studentDetailModal.show();

  try {
    const res = await fetch(`/api/admin/students/${studentId}`, { credentials: 'include' });
    const data = await res.json();
    if (!data.success) {
      modalBody.innerHTML = `<div class="alert alert-danger">${data.error || 'Failed to fetch student record'}</div>`;
      return;
    }

    const st = data.student || {};
    const prof = data.profile || {};
    const skills = data.verified_skills || [];
    const resumes = data.resumes || [];
    const roadmaps = data.roadmaps || [];

    document.getElementById('studentDetailModalTitle').textContent = `${st.full_name} - Academic & AI Profile`;

    const skillsHtml = skills.length > 0
      ? skills.map(sk => `<span class="badge bg-primary-subtle text-primary border border-primary-subtle p-2 me-1 mb-1">${escapeHtml(sk.skill_name || 'Skill')} <span class="text-muted ms-1">(${sk.proficiency_level || 'Intermediate'})</span></span>`).join('')
      : '<p class="text-muted small">No verified skills recorded yet.</p>';

    const resumeHtml = resumes.length > 0
      ? resumes.map(r => `
          <div class="p-2 border rounded bg-light mb-2 d-flex justify-content-between align-items-center">
            <div>
              <div class="fw-bold small text-dark"><i class="bi bi-file-earmark-pdf-fill text-danger me-1"></i>${escapeHtml(r.filename || 'Resume.pdf')}</div>
              <div class="text-muted" style="font-size: 0.75rem;">Parsed: ${new Date(r.uploaded_at).toLocaleString()} &bull; ${r.skills_extracted_count || 0} skills detected</div>
            </div>
            <span class="badge bg-success-subtle text-success">NLP Processed</span>
          </div>
        `).join('')
      : '<p class="text-muted small">No resume documents uploaded.</p>';

    const roadmapsHtml = roadmaps.length > 0
      ? roadmaps.map(rm => `
          <div class="p-2 border rounded bg-light mb-2">
            <div class="d-flex justify-content-between align-items-center mb-1">
              <span class="fw-bold small text-dark">${escapeHtml(rm.title)}</span>
              <span class="badge bg-purple-subtle text-purple">${rm.completion_percentage}% Done</span>
            </div>
            <div class="progress" style="height: 6px;">
              <div class="progress-bar bg-primary" style="width: ${rm.completion_percentage}%"></div>
            </div>
          </div>
        `).join('')
      : '<p class="text-muted small">No active learning roadmaps generated.</p>';

    modalBody.innerHTML = `
      <div class="row g-3">
        <div class="col-md-6">
          <div class="p-3 bg-light rounded-3 h-100">
            <h6 class="fw-bold text-dark border-bottom pb-2"><i class="bi bi-person-fill text-primary me-2"></i>Personal & Academic Info</h6>
            <div class="small mb-1"><strong>Full Name:</strong> ${escapeHtml(st.full_name)}</div>
            <div class="small mb-1"><strong>Email:</strong> ${escapeHtml(st.email)}</div>
            <div class="small mb-1"><strong>Mobile:</strong> ${escapeHtml(st.mobile || 'N/A')}</div>
            <div class="small mb-1"><strong>College:</strong> ${escapeHtml(st.college || 'N/A')}</div>
            <div class="small mb-1"><strong>Degree & Dept:</strong> ${escapeHtml(st.degree || '')} ${escapeHtml(st.department || '')}</div>
            <div class="small mb-1"><strong>Semester:</strong> ${escapeHtml(st.semester || 'N/A')}</div>
            <div class="small"><strong>Joined:</strong> ${st.created_at ? new Date(st.created_at).toLocaleDateString() : 'N/A'}</div>
          </div>
        </div>

        <div class="col-md-6">
          <div class="p-3 bg-light rounded-3 h-100">
            <h6 class="fw-bold text-dark border-bottom pb-2"><i class="bi bi-cpu-fill text-purple me-2"></i>ML Profile & Cluster</h6>
            <div class="small mb-1"><strong>Target Role:</strong> ${escapeHtml(prof.target_role || 'Not Set')}</div>
            <div class="small mb-1"><strong>Student Cluster:</strong> <span class="badge bg-purple-subtle text-purple">${escapeHtml(prof.cluster_name || 'Unassigned')}</span></div>
            <div class="small mb-1"><strong>GPA:</strong> ${prof.gpa || 'N/A'}</div>
            <div class="small mb-1"><strong>Bio:</strong> <em>${escapeHtml(prof.bio || 'None')}</em></div>
            <div class="small"><strong>Recommendations Run:</strong> ${data.recommendations_count || 0} times</div>
          </div>
        </div>

        <div class="col-12">
          <h6 class="fw-bold text-dark mt-2 mb-2"><i class="bi bi-check2-circle text-success me-2"></i>Verified Technical Skills (${skills.length})</h6>
          <div class="d-flex flex-wrap">${skillsHtml}</div>
        </div>

        <div class="col-md-6">
          <h6 class="fw-bold text-dark mt-2 mb-2"><i class="bi bi-file-earmark-text text-danger me-2"></i>Resume Records</h6>
          ${resumeHtml}
        </div>

        <div class="col-md-6">
          <h6 class="fw-bold text-dark mt-2 mb-2"><i class="bi bi-signpost-split text-info me-2"></i>Learning Roadmaps</h6>
          ${roadmapsHtml}
        </div>
      </div>
    `;
  } catch (err) {
    console.error('Error fetching student detail:', err);
    modalBody.innerHTML = `<div class="alert alert-danger">Network error connecting to student detail API.</div>`;
  }
}

// =============================================================================
// 6. Technical Skills Catalog CRUD
// =============================================================================
async function loadSkills() {
  const tbody = document.getElementById('skillsTableBody');
  if (!tbody) return;

  tbody.innerHTML = `
    <tr>
      <td colspan="7" class="text-center py-4 text-muted">
        <div class="spinner-border spinner-border-sm text-primary me-2"></div>
        Loading technical skills taxonomy...
      </td>
    </tr>
  `;

  try {
    const params = new URLSearchParams({
      page: skillsState.page,
      per_page: skillsState.perPage,
      search: skillsState.search,
      category: skillsState.category
    });

    const res = await fetch(`/api/admin/skills?${params.toString()}`, { credentials: 'include' });
    const data = await res.json();

    if (!data.success || !data.skills) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-danger">${data.error || 'Failed to load skills'}</td></tr>`;
      return;
    }

    if (data.skills.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">No technical skills matching query.</td></tr>`;
      updatePagination('skills', 0, 1, 15);
      return;
    }

    tbody.innerHTML = data.skills.map(sk => {
      const aliasesList = (sk.aliases || []).map(a => `<span class="badge bg-light text-muted border me-1">${escapeHtml(a)}</span>`).join('');

      return `
        <tr>
          <td class="text-muted small fw-bold">#${sk.id}</td>
          <td class="fw-bold text-dark">${escapeHtml(sk.name)}</td>
          <td><span class="badge bg-light text-primary border">${escapeHtml(sk.category || 'General Technical')}</span></td>
          <td>
            <span class="badge bg-success-subtle text-success">
              ${sk.student_count || 0} Students
            </span>
          </td>
          <td>
            <span class="badge bg-primary-subtle text-primary">
              ${sk.internship_count || 0} Postings
            </span>
          </td>
          <td>${aliasesList || '<span class="text-muted small">None</span>'}</td>
          <td class="text-end">
            <div class="btn-group btn-group-sm">
              <button class="btn btn-outline-primary" title="Edit" onclick="openEditSkillModal(${sk.id}, '${escapeQuotes(sk.name)}', '${escapeQuotes(sk.category || '')}', '${escapeQuotes((sk.aliases || []).join(','))}')">
                <i class="bi bi-pencil-fill"></i>
              </button>
              <button class="btn btn-outline-danger" title="Delete" onclick="confirmDelete('skill', ${sk.id}, '${escapeQuotes(sk.name)}')">
                <i class="bi bi-trash-fill"></i>
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');

    updatePagination('skills', data.total, data.page, data.per_page, data.pages);
  } catch (err) {
    console.error('Error loading skills catalog:', err);
    tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-danger">Error connecting to skills database.</td></tr>`;
  }
}

function openAddSkillModal() {
  document.getElementById('skillForm').reset();
  document.getElementById('skillFormId').value = '';
  document.getElementById('skillModalTitle').textContent = 'Add Technical Skill to Taxonomy';
  if (skillModal) skillModal.show();
}

function openEditSkillModal(id, name, category, aliasesStr) {
  document.getElementById('skillFormId').value = id;
  document.getElementById('skillModalTitle').textContent = `Edit Skill: ${name}`;
  document.getElementById('formSkillName').value = name;
  document.getElementById('formSkillCategory').value = category || 'General Technical';
  document.getElementById('formSkillAliases').value = aliasesStr;
  if (skillModal) skillModal.show();
}

async function submitSkillForm() {
  const form = document.getElementById('skillForm');
  if (!form.checkValidity()) {
    form.reportValidity();
    return;
  }

  const id = document.getElementById('skillFormId').value;
  const isEdit = Boolean(id);

  const payload = {
    name: document.getElementById('formSkillName').value.trim(),
    category: document.getElementById('formSkillCategory').value,
    aliases: document.getElementById('formSkillAliases').value
  };

  try {
    const url = isEdit ? `/api/admin/skills/${id}` : '/api/admin/skills';
    const method = isEdit ? 'PUT' : 'POST';

    const res = await fetch(url, {
      method: method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      credentials: 'include'
    });

    const data = await res.json();
    if (!data.success) {
      alert(`Error saving skill: ${data.error}`);
      return;
    }

    if (skillModal) skillModal.hide();
    await loadSkills();
    await fetchDashboardStats();
  } catch (err) {
    console.error('Error saving skill:', err);
    alert('Network error saving skill.');
  }
}

// =============================================================================
// 7. Platform Activity Audit Feed
// =============================================================================
async function loadPlatformActivity() {
  const container = document.getElementById('activityTimeline');
  if (!container) return;

  container.innerHTML = `
    <div class="text-center py-4 text-muted">
      <div class="spinner-border spinner-border-sm text-primary me-2"></div>
      Streaming latest platform operations...
    </div>
  `;

  try {
    const res = await fetch('/api/admin/activity?limit=25', { credentials: 'include' });
    const data = await res.json();

    if (!data.success || !data.activities || data.activities.length === 0) {
      container.innerHTML = `<p class="text-muted text-center py-4">No recent platform activities recorded.</p>`;
      return;
    }

    container.innerHTML = data.activities.map(act => {
      const formattedTime = act.timestamp ? new Date(act.timestamp).toLocaleString() : 'Just now';
      return `
        <div class="activity-item">
          <div class="activity-dot ${act.badge_class}">
            <i class="bi ${act.icon}"></i>
          </div>
          <div class="d-flex justify-content-between align-items-start">
            <div>
              <div class="fw-bold text-dark small">${escapeHtml(act.title)}</div>
              <div class="text-muted small">${act.details}</div>
            </div>
            <span class="text-muted" style="font-size: 0.75rem;">${formattedTime}</span>
          </div>
        </div>
      `;
    }).join('');
  } catch (err) {
    console.error('Error loading platform activity:', err);
    container.innerHTML = `<p class="text-danger text-center py-4">Failed to load activity stream.</p>`;
  }
}

// =============================================================================
// 8. Shared Deletion Handler
// =============================================================================
function confirmDelete(type, id, name) {
  deleteTarget = { type, id };
  const msgEl = document.getElementById('deleteConfirmMessage');
  if (msgEl) {
    msgEl.textContent = `Are you sure you want to permanently delete ${type} "${name}" (#${id})? This operation cannot be undone.`;
  }
  if (deleteConfirmModal) deleteConfirmModal.show();
}

async function executeDeletion() {
  if (!deleteTarget.type || !deleteTarget.id) return;

  const btn = document.getElementById('btnConfirmDelete');
  btn.disabled = true;

  try {
    let url = '';
    if (deleteTarget.type === 'internship') {
      url = `/api/admin/internships/${deleteTarget.id}`;
    } else if (deleteTarget.type === 'skill') {
      url = `/api/admin/skills/${deleteTarget.id}`;
    }

    const res = await fetch(url, { method: 'DELETE', credentials: 'include' });
    const data = await res.json();

    if (data.success) {
      if (deleteConfirmModal) deleteConfirmModal.hide();
      if (deleteTarget.type === 'internship') {
        loadInternships();
      } else if (deleteTarget.type === 'skill') {
        loadSkills();
      }
      fetchDashboardStats();
    } else {
      alert(`Deletion failed: ${data.error}`);
    }
  } catch (err) {
    console.error('Error executing delete:', err);
    alert('Network error while deleting item.');
  } finally {
    btn.disabled = false;
    deleteTarget = { type: null, id: null };
  }
}

// =============================================================================
// 9. Search & Filter Handlers with Debounce
// =============================================================================
function setupSearchListeners() {
  const debounce = (fn, delay = 350) => {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), delay);
    };
  };

  // Internship filters
  const iSearch = document.getElementById('internshipSearchInput');
  if (iSearch) {
    iSearch.addEventListener('input', debounce((e) => {
      internshipsState.search = e.target.value.trim();
      internshipsState.page = 1;
      loadInternships();
    }));
  }

  const iDomain = document.getElementById('internshipDomainFilter');
  if (iDomain) {
    iDomain.addEventListener('change', (e) => {
      internshipsState.domain = e.target.value;
      internshipsState.page = 1;
      loadInternships();
    });
  }

  const iMode = document.getElementById('internshipWorkModeFilter');
  if (iMode) {
    iMode.addEventListener('change', (e) => {
      internshipsState.workMode = e.target.value;
      internshipsState.page = 1;
      loadInternships();
    });
  }

  const iStatus = document.getElementById('internshipStatusFilter');
  if (iStatus) {
    iStatus.addEventListener('change', (e) => {
      internshipsState.isActive = e.target.value;
      internshipsState.page = 1;
      loadInternships();
    });
  }

  // Student filters
  const sSearch = document.getElementById('studentSearchInput');
  if (sSearch) {
    sSearch.addEventListener('input', debounce((e) => {
      studentsState.search = e.target.value.trim();
      studentsState.page = 1;
      loadStudents();
    }));
  }

  const sStatus = document.getElementById('studentStatusFilter');
  if (sStatus) {
    sStatus.addEventListener('change', (e) => {
      studentsState.isActive = e.target.value;
      studentsState.page = 1;
      loadStudents();
    });
  }

  // Skill filters
  const skSearch = document.getElementById('skillSearchInput');
  if (skSearch) {
    skSearch.addEventListener('input', debounce((e) => {
      skillsState.search = e.target.value.trim();
      skillsState.page = 1;
      loadSkills();
    }));
  }

  const skCategory = document.getElementById('skillCategoryFilter');
  if (skCategory) {
    skCategory.addEventListener('change', (e) => {
      skillsState.category = e.target.value;
      skillsState.page = 1;
      loadSkills();
    });
  }
}

// =============================================================================
// 10. Pagination Helper
// =============================================================================
function updatePagination(entity, total, page, perPage, pages = 1) {
  const infoEl = document.getElementById(`${entity}PaginationInfo`);
  const ulEl = document.getElementById(`${entity}Pagination`);

  const start = total === 0 ? 0 : (page - 1) * perPage + 1;
  const end = Math.min(page * perPage, total);
  if (infoEl) infoEl.textContent = `Showing ${start}–${end} of ${total}`;

  if (!ulEl) return;
  ulEl.innerHTML = '';

  if (pages <= 1) return;

  const createLi = (label, targetPage, disabled = false, active = false) => {
    const li = document.createElement('li');
    li.className = `page-item ${disabled ? 'disabled' : ''} ${active ? 'active' : ''}`;
    li.innerHTML = `<a class="page-link" href="javascript:void(0)">${label}</a>`;
    if (!disabled && !active) {
      li.addEventListener('click', () => {
        if (entity === 'internships') {
          internshipsState.page = targetPage;
          loadInternships();
        } else if (entity === 'students') {
          studentsState.page = targetPage;
          loadStudents();
        } else if (entity === 'skills') {
          skillsState.page = targetPage;
          loadSkills();
        }
      });
    }
    return li;
  };

  ulEl.appendChild(createLi('&laquo;', page - 1, page <= 1));

  for (let p = 1; p <= pages; p++) {
    if (p === 1 || p === pages || (p >= page - 1 && p <= page + 1)) {
      ulEl.appendChild(createLi(p, p, false, p === page));
    }
  }

  ulEl.appendChild(createLi('&raquo;', page + 1, page >= pages));
}

// =============================================================================
// 11. Security Escaping Utilities
// =============================================================================
function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function escapeQuotes(str) {
  if (!str) return '';
  return String(str).replace(/'/g, "\\'").replace(/"/g, '&quot;');
}

// =============================================================================
// 12. Announcements Management (Phase 13)
// =============================================================================
let allAnnouncements = [];
let announcementModal = null;

async function loadAnnouncements() {
  const tbody = document.getElementById('announcementsTableBody');
  if (!tbody) return;

  tbody.innerHTML = `
    <tr>
      <td colspan="7" class="text-center py-4 text-muted">
        <div class="spinner-border spinner-border-sm text-primary me-2"></div>
        Loading announcements...
      </td>
    </tr>
  `;

  try {
    const res = await fetch('/api/admin/announcements', { credentials: 'include' });
    const json = await res.json();
    if (!json.success || !json.announcements || json.announcements.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7" class="text-center py-4 text-muted">
            <i class="bi bi-megaphone fs-3 d-block mb-1 text-muted"></i>
            No announcements broadcast yet. Click "New Announcement" to publish your first alert.
          </td>
        </tr>
      `;
      return;
    }

    allAnnouncements = json.announcements;
    tbody.innerHTML = allAnnouncements.map(a => {
      let badgeClass = 'bg-secondary';
      if (a.priority === 'High') badgeClass = 'bg-warning text-dark';
      else if (a.priority === 'Urgent') badgeClass = 'bg-danger';

      const dateStr = a.created_at ? new Date(a.created_at).toLocaleDateString('en-US', {
        month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit'
      }) : 'N/A';

      const statusBadge = a.is_active
        ? '<span class="badge bg-success bg-opacity-10 text-success border border-success">Active</span>'
        : '<span class="badge bg-secondary bg-opacity-10 text-secondary border">Inactive</span>';

      return `
        <tr>
          <td class="fw-bold text-muted small">#${a.id}</td>
          <td>
            <div class="fw-bold text-dark">${escapeHtml(a.title)}</div>
            <div class="small text-muted text-truncate" style="max-width: 320px;">${escapeHtml(a.content)}</div>
          </td>
          <td><span class="badge ${badgeClass} small">${a.priority}</span></td>
          <td class="small text-muted">${escapeHtml(a.author_name || 'Admin')}</td>
          <td>${statusBadge}</td>
          <td class="small text-muted">${dateStr}</td>
          <td class="text-end">
            <div class="btn-group btn-group-sm">
              <button class="btn btn-outline-primary" onclick="broadcastAnnouncementNow(${a.id})" title="Broadcast to all students">
                <i class="bi bi-send"></i>
              </button>
              <button class="btn btn-outline-secondary" onclick="openEditAnnouncementModal(${a.id})" title="Edit announcement">
                <i class="bi bi-pencil"></i>
              </button>
              <button class="btn btn-outline-danger" onclick="deleteAnnouncementNow(${a.id})" title="Delete announcement">
                <i class="bi bi-trash"></i>
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');

  } catch (err) {
    console.error('Error loading announcements:', err);
    tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-danger">Failed to load announcements.</td></tr>`;
  }
}

function openNewAnnouncementModal() {
  document.getElementById('announcementFormId').value = '';
  document.getElementById('formAnnTitle').value = '';
  document.getElementById('formAnnContent').value = '';
  document.getElementById('formAnnPriority').value = 'Normal';
  document.getElementById('formAnnBroadcastNow').checked = true;

  const groupBroadcast = document.getElementById('groupBroadcastNow');
  const groupActive = document.getElementById('groupAnnActive');
  if (groupBroadcast) groupBroadcast.classList.remove('d-none');
  if (groupActive) groupActive.classList.add('d-none');

  document.getElementById('announcementModalTitle').innerHTML = '<i class="bi bi-megaphone-fill text-primary me-2"></i>New Broadcast Announcement';
  document.getElementById('btnSaveAnnouncement').innerHTML = '<i class="bi bi-send me-1"></i> Save & Publish';

  const modalEl = document.getElementById('announcementModal');
  announcementModal = new bootstrap.Modal(modalEl);
  announcementModal.show();
}

function openEditAnnouncementModal(id) {
  const ann = allAnnouncements.find(a => a.id === id);
  if (!ann) return;

  document.getElementById('announcementFormId').value = ann.id;
  document.getElementById('formAnnTitle').value = ann.title || '';
  document.getElementById('formAnnContent').value = ann.content || '';
  document.getElementById('formAnnPriority').value = ann.priority || 'Normal';

  const groupBroadcast = document.getElementById('groupBroadcastNow');
  const groupActive = document.getElementById('groupAnnActive');
  if (groupBroadcast) groupBroadcast.classList.add('d-none');
  if (groupActive) {
    groupActive.classList.remove('d-none');
    document.getElementById('formAnnActive').checked = !!ann.is_active;
  }

  document.getElementById('announcementModalTitle').innerHTML = '<i class="bi bi-pencil-square text-primary me-2"></i>Edit Announcement';
  document.getElementById('btnSaveAnnouncement').innerHTML = '<i class="bi bi-save me-1"></i> Update Announcement';

  const modalEl = document.getElementById('announcementModal');
  announcementModal = new bootstrap.Modal(modalEl);
  announcementModal.show();
}

async function submitAnnouncementForm() {
  const id = document.getElementById('announcementFormId').value;
  const title = document.getElementById('formAnnTitle').value.trim();
  const content = document.getElementById('formAnnContent').value.trim();
  const priority = document.getElementById('formAnnPriority').value;
  const broadcastNow = document.getElementById('formAnnBroadcastNow').checked;
  const isActive = document.getElementById('formAnnActive').checked;

  if (!title || !content) {
    alert('Please enter an announcement title and content.');
    return;
  }

  const btn = document.getElementById('btnSaveAnnouncement');
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Processing...`;

  try {
    let res;
    if (id) {
      // Edit PUT
      res = await fetch(`/api/admin/announcements/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({ title, content, priority, is_active: isActive })
      });
    } else {
      // Create POST
      res = await fetch('/api/admin/announcements', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({ title, content, priority, broadcast_now: broadcastNow })
      });
    }

    const json = await res.json();
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-send me-1"></i> Save & Publish`;

    if (json.success) {
      if (announcementModal) announcementModal.hide();
      alert(json.message || 'Announcement saved successfully.');
      loadAnnouncements();
    } else {
      alert(json.error || 'Failed to save announcement.');
    }
  } catch (err) {
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-send me-1"></i> Save & Publish`;
    console.error('Save announcement error:', err);
    alert('Network error while saving announcement.');
  }
}

async function broadcastAnnouncementNow(id) {
  if (!confirm(`Are you sure you want to broadcast Announcement #${id} to all active students now?`)) return;

  try {
    const res = await fetch(`/api/admin/announcements/${id}/broadcast`, {
      method: 'POST',
      credentials: 'include'
    });
    const json = await res.json();
    if (json.success) {
      alert(json.message || 'Broadcast complete.');
      loadAnnouncements();
    } else {
      alert(json.error || 'Broadcast failed.');
    }
  } catch (err) {
    console.error('Broadcast error:', err);
    alert('Network error during announcement broadcast.');
  }
}

async function deleteAnnouncementNow(id) {
  if (!confirm(`Permanently delete Announcement #${id}?`)) return;

  try {
    const res = await fetch(`/api/admin/announcements/${id}`, {
      method: 'DELETE',
      credentials: 'include'
    });
    const json = await res.json();
    if (json.success) {
      loadAnnouncements();
    } else {
      alert(json.error || 'Failed to delete announcement.');
    }
  } catch (err) {
    console.error('Delete announcement error:', err);
    alert('Failed to delete announcement.');
  }
}
