/**
 * InternAI - Advanced Skill Gap Analysis Controller
 * Real ML gap calculation, Chart.js circular coverage gauge, priority ranking, and printable report
 */

document.addEventListener('DOMContentLoaded', () => {
  initAuth();
  initSidebarToggle();
  initCoverageChart();
  loadOverviewCards();
  loadAvailableInternships();
  loadMarketSummary();
  bindEvents();
});

let currentUser = null;
let coverageChartInstance = null;
let currentInternshipId = null;
let currentReportData = null;

/**
 * Verifies session authentication
 */
async function initAuth() {
  if (window.location.protocol === 'file:') return;

  try {
    const res = await fetch('/api/auth/me');
    if (res.ok) {
      const data = await res.json();
      if (data.authenticated && data.user) {
        currentUser = data.user;
        updateUserUI(currentUser);
        return;
      }
    }
    window.location.href = 'login.html';
  } catch (err) {
    console.warn('[InternAI] Auth check failed:', err);
  }
}

function updateUserUI(user) {
  if (!user) return;
  const fullName = user.full_name || 'Alex Johnson';
  const initials = fullName.split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase();
  const dept = user.department || user.degree || 'Computer Science & AI';

  const avatar = document.getElementById('sidebarAvatar');
  if (avatar) avatar.textContent = initials;

  const nameEl = document.getElementById('sidebarUserName');
  if (nameEl) nameEl.textContent = fullName;

  const deptEl = document.getElementById('sidebarUserDept');
  if (deptEl) deptEl.textContent = dept;
}

function initSidebarToggle() {
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('show');
    });
  }
}

/**
 * Loads Section A Overview Cards from GET /api/skill-gap/overview
 */
async function loadOverviewCards() {
  try {
    const res = await fetch('/api/skill-gap/overview');
    if (res.ok) {
      const data = await res.json();
      if (data.success && data.overview) {
        const ov = data.overview;
        const totalReqEl = document.getElementById('overviewTotalRequired');
        if (totalReqEl) totalReqEl.textContent = ov.total_required_skills || 0;

        const matchedEl = document.getElementById('overviewMatchedSkills');
        if (matchedEl) matchedEl.textContent = ov.matched_skills_count || 0;

        const missingEl = document.getElementById('overviewMissingSkills');
        if (missingEl) missingEl.textContent = ov.missing_skills_count || 0;

        const pctEl = document.getElementById('overviewCoveragePct');
        if (pctEl) pctEl.textContent = `${ov.skill_coverage_percentage || 0}%`;
      }
    }
  } catch (err) {
    console.warn('[InternAI] Error fetching overview cards:', err);
  }
}

/**
 * Initializes the circular Chart.js gauge for coverage %
 */
function initCoverageChart() {
  const ctx = document.getElementById('skillGapCoverageChart');
  if (!ctx) return;

  coverageChartInstance = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['Matched Required', 'Missing Gaps'],
      datasets: [{
        data: [0, 100],
        backgroundColor: ['#1d4ed8', '#e2e8f0'],
        borderWidth: 0,
        hoverOffset: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '78%',
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: function(context) {
              return ` ${context.label}: ${context.raw}%`;
            }
          }
        }
      },
      animation: {
        animateRotate: true,
        duration: 900
      }
    }
  });
}

function updateCoverageChart(matchedPct) {
  if (!coverageChartInstance) return;
  const validPct = Math.min(Math.max(matchedPct, 0), 100);
  const remaining = Math.round((100 - validPct) * 10) / 10;

  let primaryColor = '#1d4ed8';
  if (validPct >= 80) primaryColor = '#10b981';
  else if (validPct >= 50) primaryColor = '#f59e0b';
  else primaryColor = '#ef4444';

  coverageChartInstance.data.datasets[0].data = [validPct, remaining];
  coverageChartInstance.data.datasets[0].backgroundColor = [primaryColor, '#e2e8f0'];
  coverageChartInstance.update();
}

/**
 * Loads available internships from the backend
 */
async function loadAvailableInternships() {
  const selector = document.getElementById('internshipSelector');
  if (!selector) return;

  const urlParams = new URLSearchParams(window.location.search);
  const presetId = urlParams.get('internship_id');

  try {
    const res = await fetch('/api/skill-gap/internships');
    if (res.ok) {
      const data = await res.json();
      if (data.success && data.internships && data.internships.length > 0) {
        selector.innerHTML = '';
        data.internships.forEach(item => {
          const opt = document.createElement('option');
          opt.value = item.id;
          opt.textContent = `${item.title} - ${item.company} (${item.required_skills_count} Required Skills)`;
          selector.appendChild(opt);
        });

        if (presetId && selector.querySelector(`option[value="${presetId}"]`)) {
          selector.value = presetId;
          currentInternshipId = presetId;
        } else {
          currentInternshipId = data.internships[0].id;
          selector.value = currentInternshipId;
        }

        runSkillGapAnalysis(currentInternshipId);
        return;
      }
    }
    selector.innerHTML = '<option value="" disabled selected>No active internships found.</option>';
  } catch (err) {
    console.warn('[InternAI] Error fetching internships:', err);
    selector.innerHTML = '<option value="" disabled selected>Error loading internships.</option>';
  }
}

/**
 * Triggers ML skill gap evaluation against selected internship via POST /api/skill-gap/analyze
 */
async function runSkillGapAnalysis(internshipId) {
  if (!internshipId) return;

  const loadingEl = document.getElementById('loadingState');
  const contentEl = document.getElementById('analysisContent');

  if (loadingEl) loadingEl.classList.remove('d-none');
  if (contentEl) contentEl.classList.add('opacity-50');

  try {
    const res = await fetch('/api/skill-gap/analyze', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      body: JSON.stringify({ internship_id: parseInt(internshipId, 10) })
    });

    if (res.ok) {
      const data = await res.json();
      if (data.success && data.report) {
        currentReportData = data.report;
        renderAnalysisReport(data.report);
      }
    } else {
      console.error('[InternAI] Skill gap analysis API returned error:', res.status);
    }
  } catch (err) {
    console.error('[InternAI] Network error running skill gap analysis:', err);
  } finally {
    if (loadingEl) loadingEl.classList.add('d-none');
    if (contentEl) contentEl.classList.remove('opacity-50');
  }
}

/**
 * Renders the full analytical gap report on the page
 */
function renderAnalysisReport(report) {
  if (!report) return;

  // 1. Title & Meta
  const titleEl = document.getElementById('internshipTitleDisplay');
  if (titleEl) titleEl.textContent = report.internship_title || 'Target Internship';

  const compLocEl = document.getElementById('internshipCompanyLocation');
  if (compLocEl) compLocEl.innerHTML = `<strong>${report.company || 'Company'}</strong> &bull; ${report.domain || 'Technology'}`;

  const domainBadge = document.getElementById('internshipDomainBadge');
  if (domainBadge) domainBadge.textContent = report.domain || 'Tech';

  // 2. Readiness Percentage & Badge
  const readiness = report.readiness_percentage !== undefined ? report.readiness_percentage : 0;
  const pctDisplay = document.getElementById('coveragePercentageDisplay');
  if (pctDisplay) pctDisplay.textContent = `${readiness}%`;

  updateCoverageChart(readiness);

  const statusBadge = document.getElementById('readinessStatusBadge');
  if (statusBadge) {
    statusBadge.textContent = report.readiness_status || 'Evaluated';
    statusBadge.className = 'badge px-3 py-2 fs-6';
    if (report.readiness_status === 'Ready') {
      statusBadge.classList.add('bg-success', 'text-white');
    } else if (report.readiness_status === 'Needs Preparation') {
      statusBadge.classList.add('bg-warning', 'text-dark');
    } else {
      statusBadge.classList.add('bg-danger', 'text-white');
    }
  }

  // 3. Stat counters
  const matchedCountEl = document.getElementById('statMatchedCount');
  if (matchedCountEl) matchedCountEl.textContent = report.matched_skills_count || 0;

  const missingReqCountEl = document.getElementById('statMissingRequiredCount');
  if (missingReqCountEl) missingReqCountEl.textContent = (report.missing_required || []).length;

  const missingPrefCountEl = document.getElementById('statMissingPreferredCount');
  if (missingPrefCountEl) missingPrefCountEl.textContent = (report.missing_preferred || []).length;

  // Header counts
  const matchedHdrEl = document.getElementById('matchedSkillsHeaderCount');
  if (matchedHdrEl) matchedHdrEl.textContent = report.matched_skills_count || 0;

  const missingHdrEl = document.getElementById('missingSkillsHeaderCount');
  if (missingHdrEl) missingHdrEl.textContent = report.missing_skills_count || 0;

  // Update Overview Cards to reflect current selected internship
  const ovReqEl = document.getElementById('overviewTotalRequired');
  if (ovReqEl) ovReqEl.textContent = (report.matched_skills_count || 0) + (report.missing_skills_count || 0);

  const ovMatchedEl = document.getElementById('overviewMatchedSkills');
  if (ovMatchedEl) ovMatchedEl.textContent = report.matched_skills_count || 0;

  const ovMissingEl = document.getElementById('overviewMissingSkills');
  if (ovMissingEl) ovMissingEl.textContent = report.missing_skills_count || 0;

  const ovPctEl = document.getElementById('overviewCoveragePct');
  if (ovPctEl) ovPctEl.textContent = `${readiness}%`;

  // 4. Progress Bars
  const reqCov = report.required_coverage || {};
  const reqPct = reqCov.is_available ? reqCov.percentage : 0;
  const reqTextEl = document.getElementById('mandatoryCoverageText');
  if (reqTextEl) reqTextEl.textContent = reqCov.display || `${reqPct}%`;
  const reqBar = document.getElementById('mandatoryProgressBar');
  if (reqBar) reqBar.style.width = `${reqPct}%`;

  const prefCov = report.preferred_coverage || {};
  const prefPct = prefCov.is_available ? prefCov.percentage : 0;
  const prefTextEl = document.getElementById('preferredCoverageText');
  if (prefTextEl) prefTextEl.textContent = prefCov.display || `${prefPct}%`;
  const prefBar = document.getElementById('preferredProgressBar');
  if (prefBar) prefBar.style.width = `${prefPct}%`;

  // 5. Diagnostic Alert Box
  const diagNarrative = document.getElementById('diagnosticNarrativeText');
  if (diagNarrative) diagNarrative.textContent = report.diagnostic_narrative || '';

  // 6. Matched Skills List (Section B: Green Badges & Verified Proficiencies)
  const matchedContainer = document.getElementById('matchedSkillsContainer');
  if (matchedContainer) {
    const matchedList = report.matched_skills || [];
    if (matchedList.length === 0) {
      matchedContainer.innerHTML = `
        <div class="text-center py-4 text-muted small">
          <i class="bi bi-info-circle fs-3 d-block mb-2"></i>
          No verified skills match this internship's criteria yet.
        </div>
      `;
    } else {
      matchedContainer.innerHTML = matchedList.map(item => {
        const prof = item.student_proficiency || 'intermediate';
        const isMandatory = item.is_mandatory;
        const profGap = item.proficiency_gap || 0;
        const profBadge = prof === 'advanced' ? 'bg-primary' : (prof === 'intermediate' ? 'bg-info' : 'bg-secondary');

        return `
          <div class="p-3 bg-light rounded-3 d-flex justify-content-between align-items-center">
            <div class="d-flex align-items-center gap-2">
              <span class="badge bg-success-subtle text-success p-2 fs-6">
                <i class="bi bi-check-circle-fill"></i>
              </span>
              <div>
                <strong class="text-dark">${item.name}</strong>
                <div class="text-muted small">${item.category || 'Technical'} ${isMandatory ? '&bull; <span class="text-primary fw-semibold">Mandatory</span>' : '&bull; Preferred'}</div>
              </div>
            </div>
            <div class="d-flex align-items-center gap-2">
              <span class="badge ${profBadge} text-capitalize">${prof} Level</span>
              ${profGap > 0 ? `<span class="badge bg-warning-subtle text-warning small">Level Gap: -${profGap}</span>` : `<span class="badge bg-success-subtle text-success small"><i class="bi bi-check"></i> Meets Level</span>`}
            </div>
          </div>
        `;
      }).join('');
    }
  }

  // 7. Missing Skills & Priority Gaps List (Section C & E: Red/Warning Badges & Priorities)
  const missingContainer = document.getElementById('missingSkillsContainer');
  if (missingContainer) {
    const prioritizedGaps = report.prioritized_gaps || [];
    if (prioritizedGaps.length === 0) {
      missingContainer.innerHTML = `
        <div class="text-center py-4 text-success small">
          <i class="bi bi-patch-check-fill fs-3 d-block mb-2"></i>
          <strong>Zero Skill Gaps!</strong> You possess all required and preferred competencies for this role.
        </div>
      `;
    } else {
      missingContainer.innerHTML = prioritizedGaps.map(gap => {
        const isHigh = gap.priority_level === 'High';
        const isMed = gap.priority_level === 'Medium';
        const pBadgeClass = isHigh ? 'priority-high' : (isMed ? 'priority-medium' : 'badge-info');
        const iconColor = isHigh ? 'text-danger' : (isMed ? 'text-warning' : 'text-info');
        const freq = gap.market_frequency || 1;

        return `
          <div class="p-3 bg-light rounded-3 mb-2 border-start border-4 ${isHigh ? 'border-danger' : 'border-warning'}">
            <div class="d-flex justify-content-between align-items-center mb-1">
              <div class="d-flex align-items-center gap-2">
                <i class="bi ${isHigh ? 'bi-exclamation-octagon-fill text-danger' : 'bi-exclamation-triangle-fill text-warning'}"></i>
                <strong class="text-dark">${gap.name}</strong>
                <span class="text-muted small">(${gap.category})</span>
              </div>
              <span class="skill-priority-badge ${pBadgeClass}">
                ${gap.priority_level} Priority
              </span>
            </div>
            <div class="text-muted small mb-1">${gap.explanation || gap.recommendation_text || ''}</div>
            <div class="text-muted" style="font-size: 0.72rem;">
              <i class="bi bi-briefcase me-1"></i>Required in <strong>${freq}</strong> active internship roles across the portal.
            </div>
          </div>
        `;
      }).join('');
    }
  }

  // 8. Roadmap Link URL
  const roadmapBtn = document.getElementById('generateRoadmapBtn');
  if (roadmapBtn) {
    roadmapBtn.href = `roadmap.html?internship_id=${report.internship_id}`;
  }

  const topRoadmapBtn = document.getElementById('topNavRoadmapBtn');
  if (topRoadmapBtn) {
    topRoadmapBtn.href = `roadmap.html?internship_id=${report.internship_id}`;
  }
}

/**
 * Loads cross-market summary metrics
 */
async function loadMarketSummary() {
  try {
    const res = await fetch('/api/skill-gap/summary');
    if (res.ok) {
      const data = await res.json();
      if (data.success && data.summary) {
        const s = data.summary;
        const avgEl = document.getElementById('summaryAvgReadiness');
        if (avgEl) avgEl.textContent = `${s.average_readiness || 0}%`;

        const narrEl = document.getElementById('summaryNarrativeText');
        if (narrEl) narrEl.textContent = s.summary_text || '';

        const gapsContainer = document.getElementById('summaryTopGapsContainer');
        if (gapsContainer && s.top_skill_gaps) {
          if (s.top_skill_gaps.length === 0) {
            gapsContainer.innerHTML = '<span class="text-muted small">No recurring gaps identified.</span>';
          } else {
            gapsContainer.innerHTML = s.top_skill_gaps.map(g => `
              <span class="badge ${g.priority === 'High' ? 'bg-danger-subtle text-danger' : 'bg-warning-subtle text-warning'} p-2 fs-6">
                <i class="bi bi-arrow-up-right"></i> ${g.skill_name} <span class="badge bg-white text-dark ms-1">Impact: ${g.impact_score}</span>
              </span>
            `).join('');
          }
        }
      }
    }
  } catch (err) {
    console.warn('[InternAI] Error fetching market summary:', err);
  }
}

/**
 * Section G: Loads printable report data and opens report modal
 */
async function showPrintableReport() {
  if (!currentInternshipId) return;

  try {
    const res = await fetch(`/api/skill-gap/report/${currentInternshipId}`);
    if (res.ok) {
      const data = await res.json();
      if (data.success && data.report_data) {
        const rd = data.report_data;
        const rep = rd.report;

        document.getElementById('rptGeneratedDate').textContent = rd.generated_at || '';
        document.getElementById('rptStudentName').textContent = rd.student_name || 'Alex Johnson';
        document.getElementById('rptDepartment').textContent = `${rd.degree || ''} ${rd.department || ''} - ${rd.college || ''}`;
        document.getElementById('rptTargetRole').textContent = rep.internship_title || '';
        document.getElementById('rptCompany').textContent = `${rep.company || ''} (${rep.domain || ''})`;
        document.getElementById('rptReadinessBadge').textContent = `${rep.readiness_percentage}% Skill Coverage`;

        document.getElementById('rptMatchedCount').textContent = rep.matched_skills_count || 0;
        document.getElementById('rptMissingReqCount').textContent = (rep.missing_required || []).length;
        document.getElementById('rptMissingPrefCount').textContent = (rep.missing_preferred || []).length;

        // Render matched pills
        const mCont = document.getElementById('rptMatchedContainer');
        if (mCont) {
          mCont.innerHTML = (rep.matched_skills || []).map(s => `
            <span class="badge bg-success text-white p-2">
              <i class="bi bi-check"></i> ${s.name} (${s.student_proficiency || 'Intermediate'})
            </span>
          `).join('');
        }

        // Render missing prioritized list
        const misCont = document.getElementById('rptMissingContainer');
        if (misCont) {
          misCont.innerHTML = (rep.prioritized_gaps || []).map(g => `
            <div class="p-2 mb-2 bg-light border rounded d-flex justify-content-between align-items-center">
              <div>
                <strong>${g.name}</strong> <span class="text-muted small">(${g.category})</span>
                <div class="text-muted small">${g.explanation || ''}</div>
              </div>
              <span class="badge ${g.priority_level === 'High' ? 'bg-danger' : 'bg-warning text-dark'}">
                ${g.priority_level} Priority
              </span>
            </div>
          `).join('');
        }

        // Open modal
        const modalEl = document.getElementById('reportModal');
        if (modalEl && window.bootstrap && window.bootstrap.Modal) {
          const bsModal = new bootstrap.Modal(modalEl);
          bsModal.show();
        }
      }
    }
  } catch (err) {
    console.error('[InternAI] Error generating printable report:', err);
  }
}

/**
 * Event bindings
 */
function bindEvents() {
  const selector = document.getElementById('internshipSelector');
  if (selector) {
    selector.addEventListener('change', (e) => {
      currentInternshipId = e.target.value;
      runSkillGapAnalysis(currentInternshipId);
    });
  }

  const refreshBtn = document.getElementById('refreshAnalysisBtn');
  if (refreshBtn) {
    refreshBtn.addEventListener('click', () => {
      if (currentInternshipId) {
        runSkillGapAnalysis(currentInternshipId);
      }
    });
  }

  const printBtn = document.getElementById('printReportBtn');
  if (printBtn) printBtn.addEventListener('click', showPrintableReport);

  const topPrintBtn = document.getElementById('printReportTopBtn');
  if (topPrintBtn) topPrintBtn.addEventListener('click', showPrintableReport);

  const viewReportBtn = document.getElementById('viewReportModalBtn');
  if (viewReportBtn) viewReportBtn.addEventListener('click', showPrintableReport);

  // Logout triggers
  document.querySelectorAll('.logout-btn').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      e.preventDefault();
      try {
        await fetch('/api/auth/logout', { method: 'POST' });
      } catch (err) {
        console.warn('Logout request failed:', err);
      } finally {
        window.location.href = 'login.html';
      }
    });
  });
}
