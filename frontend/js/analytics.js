/**
 * InternAI - Analytics, Reports & Exports JavaScript Client
 * Manages dynamic Chart.js visualizations, quantitative metrics,
 * temporal filter toggling, and PDF/CSV downloads for Students and Administrators.
 */

// =============================================================================
// Global State & Chart Instances
// =============================================================================
let currentUser = null;
let currentAdminFilter = 'all';

let studentCharts = {
  matchedVsMissing: null,
  proficiency: null,
  category: null,
  topMatches: null,
  recDomains: null,
  roadmapStatus: null
};

let adminCharts = {
  activityTrend: null,
  categoryShare: null,
  demandedSkills: null,
  commonGaps: null
};

// =============================================================================
// Initialization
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

  // Verify authentication
  const authSuccess = await verifyAuthSession();
  if (!authSuccess) return;

  // Initialize View based on user role
  if (currentUser.role === 'admin') {
    setupAdminView();
    await loadAdminAnalytics('all');
  } else {
    setupStudentView();
    await loadStudentAnalytics();
  }
});

// =============================================================================
// 1. Session Verification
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
    updateSidebarUser(currentUser);
    return true;
  } catch (err) {
    console.error('Session verification error:', err);
    window.location.href = 'login.html';
    return false;
  }
}

function updateSidebarUser(user) {
  const nameEl = document.getElementById('sidebarUserName');
  const roleEl = document.getElementById('sidebarUserRole');
  const avatarEl = document.getElementById('sidebarAvatar');

  if (nameEl) nameEl.textContent = user.full_name || 'User';
  if (roleEl) roleEl.textContent = user.role === 'admin' ? 'Super Administrator' : (user.department || 'Student');
  if (avatarEl) {
    const initials = (user.full_name || 'AI')
      .split(' ')
      .map(w => w[0])
      .join('')
      .substring(0, 2)
      .toUpperCase();
    avatarEl.textContent = initials || 'AJ';
    if (user.role === 'admin') {
      avatarEl.style.background = '#1d4ed8';
      avatarEl.style.color = '#ffffff';
    }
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
// 2. View Mode Switchers
// =============================================================================
function setupStudentView() {
  document.getElementById('studentNavLinks')?.classList.remove('d-none');
  document.getElementById('adminNavLinks')?.classList.add('d-none');
  document.getElementById('studentAnalyticsView')?.classList.remove('d-none');
  document.getElementById('adminAnalyticsView')?.classList.add('d-none');

  const badge = document.getElementById('portalBadge');
  if (badge) {
    badge.textContent = 'STUDENT';
    badge.style.background = '#eff6ff';
    badge.style.color = '#1d4ed8';
  }
}

function setupAdminView() {
  document.getElementById('studentNavLinks')?.classList.add('d-none');
  document.getElementById('adminNavLinks')?.classList.remove('d-none');
  document.getElementById('studentAnalyticsView')?.classList.add('d-none');
  document.getElementById('adminAnalyticsView')?.classList.remove('d-none');

  document.querySelectorAll('.admin-only-item').forEach(el => el.classList.remove('d-none'));

  const heading = document.getElementById('pageMainHeading');
  const subHeading = document.getElementById('pageSubHeading');
  const badge = document.getElementById('portalBadge');

  if (heading) heading.textContent = 'Platform Intelligence & Institutional Analytics';
  if (subHeading) subHeading.textContent = 'Executive cross-departmental metrics, employer skill demands, and cohort trajectories';
  if (badge) {
    badge.textContent = 'ADMIN';
    badge.style.background = '#fef2f2';
    badge.style.color = '#dc2626';
  }
}

// =============================================================================
// 3. Student Analytics Logic & Visualizations
// =============================================================================
async function loadStudentAnalytics() {
  await Promise.all([
    fetchStudentOverview(),
    fetchStudentSkillsAnalytics(),
    fetchStudentRecommendationsAnalytics(),
    fetchStudentRoadmapAnalytics()
  ]);
}

async function fetchStudentOverview() {
  try {
    const res = await fetch('/api/analytics/student/overview', { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.success || !data.overview) return;

    const ov = data.overview;
    const setVal = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };

    setVal('stTotalRecs', ov.total_recommendations || 0);
    setVal('stTotalSkills', ov.total_skills_identified || 0);
    setVal('stMissingSkills', ov.total_missing_skills || 0);
    setVal('stAvgCoverage', `${ov.average_skill_coverage || 0}%`);
    setVal('stCompletedModules', `${ov.completed_learning_modules || 0}/${ov.total_learning_modules || 0}`);
    setVal('stRoadmapProgress', `${ov.roadmap_completion_percentage || 0}%`);

    // Render Critical Missing Skills list
    const rankingList = document.getElementById('missingSkillsRankingList');
    if (rankingList) {
      const missing = ov.most_important_missing_skills || [];
      if (missing.length === 0) {
        rankingList.innerHTML = `<div class="p-3 text-center text-muted small">No significant skill deficits detected! Great job!</div>`;
      } else {
        rankingList.innerHTML = missing.map((item, idx) => `
          <div class="list-group-item d-flex justify-content-between align-items-center p-3">
            <div>
              <div class="fw-bold text-dark small">
                <span class="badge bg-danger-subtle text-danger border border-danger-subtle me-2">#${idx + 1}</span>
                ${escapeHtml(item.skill)}
              </div>
              <div class="text-muted" style="font-size: 0.75rem;">Required across ${item.count} target opportunities</div>
            </div>
            <a href="roadmap.html" class="btn btn-sm btn-outline-custom" style="font-size: 0.75rem;">
              <i class="bi bi-plus-lg me-1"></i> Add to Roadmap
            </a>
          </div>
        `).join('');
      }
    }
  } catch (err) {
    console.error('Error fetching student overview:', err);
  }
}

async function fetchStudentSkillsAnalytics() {
  try {
    const res = await fetch('/api/analytics/student/skills', { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.success) return;

    // 1. Matched vs Missing Chart
    renderMatchedVsMissingChart(data.matched_vs_missing_chart);

    // 2. Proficiency Chart
    renderProficiencyChart(data.proficiency_chart);

    // 3. Category Distribution Chart
    renderCategoryDistributionChart(data.category_distribution_chart);
  } catch (err) {
    console.error('Error fetching student skills analytics:', err);
  }
}

function renderMatchedVsMissingChart(chartData) {
  const canvas = document.getElementById('matchedVsMissingChart');
  if (!canvas) return;
  if (studentCharts.matchedVsMissing) studentCharts.matchedVsMissing.destroy();

  studentCharts.matchedVsMissing = new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels: chartData.labels,
      datasets: [{
        data: chartData.data,
        backgroundColor: ['#10b981', '#ef4444'],
        borderWidth: 2,
        borderColor: '#ffffff'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { font: { family: 'Plus Jakarta Sans', size: 12 }, padding: 14 }
        }
      },
      cutout: '70%'
    }
  });
}

function renderProficiencyChart(chartData) {
  const canvas = document.getElementById('skillProficiencyChart');
  if (!canvas) return;
  if (studentCharts.proficiency) studentCharts.proficiency.destroy();

  studentCharts.proficiency = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: chartData.labels,
      datasets: [{
        label: 'Skill Count',
        data: chartData.data,
        backgroundColor: ['#93c5fd', '#3b82f6', '#1d4ed8'],
        borderRadius: 6
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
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

function renderCategoryDistributionChart(chartData) {
  const canvas = document.getElementById('categoryDistributionChart');
  if (!canvas) return;
  if (studentCharts.category) studentCharts.category.destroy();

  const palette = ['#1d4ed8', '#06b6d4', '#8b5cf6', '#10b981', '#f59e0b', '#ec4899'];

  studentCharts.category = new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels: chartData.labels,
      datasets: [{
        data: chartData.data,
        backgroundColor: palette.slice(0, chartData.labels.length),
        borderWidth: 2,
        borderColor: '#ffffff'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { font: { family: 'Plus Jakarta Sans', size: 11 }, padding: 10 }
        }
      },
      cutout: '65%'
    }
  });
}

async function fetchStudentRecommendationsAnalytics() {
  const tbody = document.getElementById('recommendationsAnalyticsTable');
  try {
    const res = await fetch('/api/analytics/student/recommendations', { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.success) return;

    // Render Top Matches Chart
    renderTopMatchesChart(data.top_matches_chart);

    // Render Domains Chart
    renderRecDomainsChart(data.domain_distribution_chart);

    // Populate Table
    if (tbody) {
      const recs = data.recommendations || [];
      if (recs.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">No recommendations generated yet. Visit the Recommendations tab to trigger AI matching.</td></tr>`;
        return;
      }

      tbody.innerHTML = recs.map(r => {
        const matchedPills = (r.matched_skills || []).map(s => `<span class="skill-pill-matched">${escapeHtml(s)}</span>`).join('');
        const missingPills = (r.missing_skills || []).map(s => `<span class="skill-pill-missing">${escapeHtml(s)}</span>`).join('');

        return `
          <tr>
            <td>
              <div class="fw-bold text-dark">${escapeHtml(r.title)}</div>
              <div class="small text-muted">${escapeHtml(r.company)} &bull; ${escapeHtml(r.location || 'Remote')}</div>
            </td>
            <td><span class="badge bg-light text-dark border">${escapeHtml(r.domain || 'Software Dev')}</span></td>
            <td>
              <span class="badge bg-primary-subtle text-primary border border-primary-subtle px-2 py-1 fs-6 fw-bold">
                ${r.match_percentage}%
              </span>
            </td>
            <td>
              <div class="d-flex align-items-center gap-2">
                <div class="progress flex-grow-1" style="height: 6px; width: 65px;">
                  <div class="progress-bar bg-success" style="width: ${r.required_skill_coverage}%"></div>
                </div>
                <span class="small fw-semibold">${r.required_skill_coverage}%</span>
              </div>
            </td>
            <td>
              <div class="d-flex align-items-center gap-2">
                <div class="progress flex-grow-1" style="height: 6px; width: 65px;">
                  <div class="progress-bar bg-info" style="width: ${r.preferred_skill_coverage}%"></div>
                </div>
                <span class="small fw-semibold">${r.preferred_skill_coverage}%</span>
              </div>
            </td>
            <td style="max-width: 250px;">
              <div>${matchedPills || '<span class="text-muted small">None</span>'}</div>
              <div>${missingPills}</div>
            </td>
            <td>
              <div class="small text-muted" style="max-width: 240px;">
                ${escapeHtml(r.explanation || 'Matches student profile competencies.')}
              </div>
            </td>
          </tr>
        `;
      }).join('');
    }
  } catch (err) {
    console.error('Error fetching recommendations analytics:', err);
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-danger">Failed to load recommendation records.</td></tr>`;
    }
  }
}

function renderTopMatchesChart(chartData) {
  const canvas = document.getElementById('topMatchesChart');
  if (!canvas) return;
  if (studentCharts.topMatches) studentCharts.topMatches.destroy();

  studentCharts.topMatches = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: chartData.labels,
      datasets: [{
        label: 'Match Compatibility (%)',
        data: chartData.data,
        backgroundColor: '#1d4ed8',
        borderRadius: 6
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: {
          min: 0,
          max: 100,
          ticks: { font: { family: 'Plus Jakarta Sans' } },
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

function renderRecDomainsChart(chartData) {
  const canvas = document.getElementById('recDomainsChart');
  if (!canvas) return;
  if (studentCharts.recDomains) studentCharts.recDomains.destroy();

  const palette = ['#1d4ed8', '#3b82f6', '#06b6d4', '#10b981', '#f59e0b'];

  studentCharts.recDomains = new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels: chartData.labels,
      datasets: [{
        data: chartData.data,
        backgroundColor: palette.slice(0, chartData.labels.length),
        borderWidth: 2,
        borderColor: '#ffffff'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { font: { family: 'Plus Jakarta Sans', size: 10 }, padding: 8 }
        }
      },
      cutout: '60%'
    }
  });
}

async function fetchStudentRoadmapAnalytics() {
  try {
    const res = await fetch('/api/analytics/student/roadmap', { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.success) return;

    // Render Status Chart
    renderRoadmapStatusChart(data.module_status_chart);

    // Populate Container
    const container = document.getElementById('roadmapSummaryContainer');
    if (container) {
      const roadmaps = data.roadmaps || [];
      if (roadmaps.length === 0) {
        container.innerHTML = `
          <div class="text-center py-3 text-muted small">
            No active learning roadmaps enrolled. Visit the Learning Roadmap page to generate a custom curriculum.
          </div>
        `;
        return;
      }

      container.innerHTML = roadmaps.map(rm => `
        <div class="p-3 bg-light rounded-3 mb-2 border">
          <div class="d-flex justify-content-between align-items-center mb-1">
            <span class="fw-bold small text-dark">${escapeHtml(rm.title)}</span>
            <span class="badge bg-purple-subtle text-purple">${rm.completion_percentage}% Progress</span>
          </div>
          <div class="small text-muted mb-2">${escapeHtml(rm.target_internship)} &bull; ${rm.completed_modules}/${rm.total_modules} Modules Completed</div>
          <div class="progress" style="height: 6px;">
            <div class="progress-bar bg-primary" style="width: ${rm.completion_percentage}%"></div>
          </div>
        </div>
      `).join('');
    }
  } catch (err) {
    console.error('Error fetching roadmap analytics:', err);
  }
}

function renderRoadmapStatusChart(chartData) {
  const canvas = document.getElementById('roadmapStatusChart');
  if (!canvas) return;
  if (studentCharts.roadmapStatus) studentCharts.roadmapStatus.destroy();

  studentCharts.roadmapStatus = new Chart(canvas, {
    type: 'pie',
    data: {
      labels: chartData.labels,
      datasets: [{
        data: chartData.data,
        backgroundColor: ['#10b981', '#f59e0b', '#94a3b8'],
        borderWidth: 2,
        borderColor: '#ffffff'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { font: { family: 'Plus Jakarta Sans', size: 10 }, padding: 8 }
        }
      }
    }
  });
}

// =============================================================================
// 4. Administrator Platform Analytics Logic
// =============================================================================
async function loadAdminAnalytics(daysFilter = 'all') {
  currentAdminFilter = daysFilter;
  await Promise.all([
    fetchAdminOverview(daysFilter),
    fetchAdminTrends(daysFilter)
  ]);
}

function setAdminDateFilter(days) {
  document.querySelectorAll('.filter-btn-pill').forEach(btn => {
    btn.classList.toggle('active', btn.getAttribute('data-days') === days);
  });
  loadAdminAnalytics(days);
}

function downloadAdminExecutivePDF() {
  const url = `/api/reports/admin/analytics/pdf?days=${currentAdminFilter}`;
  window.open(url, '_blank');
}

async function fetchAdminOverview(daysFilter) {
  try {
    const res = await fetch(`/api/analytics/admin/overview?days=${daysFilter}`, { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.success || !data.summary) return;

    const s = data.summary;
    const setVal = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };

    setVal('admTotalStudents', s.students_in_period || s.total_students);
    setVal('admActiveInternships', s.active_internships);
    setVal('admTotalRecs', s.recommendations_in_period || s.total_recommendations);
    setVal('admAvgRoadmapProgress', `${s.average_roadmap_completion_pct}%`);

    const label = document.getElementById('adminStudentFilterLabel');
    if (label) {
      label.textContent = daysFilter === 'all' ? 'Total' : `Last ${daysFilter}d`;
    }
  } catch (err) {
    console.error('Error fetching admin overview:', err);
  }
}

async function fetchAdminTrends(daysFilter) {
  try {
    const res = await fetch(`/api/analytics/admin/trends?days=${daysFilter}`, { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.success || !data.trends) return;

    const t = data.trends;

    // 1. Activity Trend Chart
    renderAdminActivityTrendChart(t.registration_trend_chart, t.recommendation_trend_chart);

    // 2. Category Share Chart
    renderAdminCategoryShareChart(t.category_distribution_chart);

    // 3. Demanded Skills Chart
    renderAdminDemandedSkillsChart(t.top_demanded_skills_chart);

    // 4. Common Skill Gaps Chart
    renderAdminCommonGapsChart(t.common_skill_gaps_chart);
  } catch (err) {
    console.error('Error fetching admin trends:', err);
  }
}

function renderAdminActivityTrendChart(regChart, recChart) {
  const canvas = document.getElementById('adminActivityTrendChart');
  if (!canvas) return;
  if (adminCharts.activityTrend) adminCharts.activityTrend.destroy();

  adminCharts.activityTrend = new Chart(canvas, {
    type: 'line',
    data: {
      labels: regChart.labels,
      datasets: [
        {
          label: 'Recommendations Run',
          data: recChart.data,
          borderColor: '#1d4ed8',
          backgroundColor: 'rgba(29, 78, 216, 0.08)',
          fill: true,
          tension: 0.35,
          pointRadius: 4
        },
        {
          label: 'Student Registrations',
          data: regChart.data,
          borderColor: '#10b981',
          backgroundColor: 'transparent',
          borderDash: [5, 5],
          tension: 0.35,
          pointRadius: 4
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'top',
          labels: { font: { family: 'Plus Jakarta Sans', size: 11 } }
        }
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

function renderAdminCategoryShareChart(chartData) {
  const canvas = document.getElementById('adminCategoryShareChart');
  if (!canvas) return;
  if (adminCharts.categoryShare) adminCharts.categoryShare.destroy();

  const palette = ['#1d4ed8', '#3b82f6', '#06b6d4', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899'];

  adminCharts.categoryShare = new Chart(canvas, {
    type: 'doughnut',
    data: {
      labels: chartData.labels,
      datasets: [{
        data: chartData.data,
        backgroundColor: palette.slice(0, chartData.labels.length),
        borderWidth: 2,
        borderColor: '#ffffff'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { font: { family: 'Plus Jakarta Sans', size: 10 }, padding: 8 }
        }
      },
      cutout: '65%'
    }
  });
}

function renderAdminDemandedSkillsChart(chartData) {
  const canvas = document.getElementById('adminDemandedSkillsChart');
  if (!canvas) return;
  if (adminCharts.demandedSkills) adminCharts.demandedSkills.destroy();

  adminCharts.demandedSkills = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: chartData.labels,
      datasets: [{
        label: 'Active Postings Demanding Skill',
        data: chartData.data,
        backgroundColor: '#1d4ed8',
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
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

function renderAdminCommonGapsChart(chartData) {
  const canvas = document.getElementById('adminCommonGapsChart');
  if (!canvas) return;
  if (adminCharts.commonGaps) adminCharts.commonGaps.destroy();

  adminCharts.commonGaps = new Chart(canvas, {
    type: 'bar',
    data: {
      labels: chartData.labels,
      datasets: [{
        label: 'Students Missing Skill',
        data: chartData.data,
        backgroundColor: '#ef4444',
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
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

// =============================================================================
// Helper Functions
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
