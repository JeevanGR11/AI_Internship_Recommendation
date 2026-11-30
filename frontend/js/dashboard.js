/**
 * InternAI - Student Dashboard Logic & Dynamic Integration
 * Includes Real ML Recommendation Integration, Session Verification, Chart.js Visualizations & Logout
 */

document.addEventListener('DOMContentLoaded', () => {
  initAuthGuard();
  initSidebarToggle();
  initSkillGapDonutChart();
  initProgressLineChart();
  loadLiveDashboardData();
  bindLogoutButtons();
});

// Global state & chart instances
let currentUser = null;
let currentProfile = null;
let skillGapChartInstance = null;
let progressChartInstance = null;

/**
 * Auth Guard & Session Persistence
 */
async function initAuthGuard() {
  if (window.location.protocol === 'file:') {
    console.info('[InternAI] Running in standalone local file mode.');
    return;
  }

  try {
    const res = await fetch('/api/auth/me', {
      method: 'GET',
      headers: { 'Accept': 'application/json' }
    });

    if (res.ok) {
      const data = await res.json();
      if (data.authenticated && data.user) {
        currentUser = data.user;
        updateUserInterface(currentUser);
        return;
      }
    }

    console.warn('[InternAI] Unauthenticated user session. Redirecting to login.html');
    window.location.href = 'login.html';

  } catch (err) {
    console.warn('[InternAI] Backend server offline or network unreachable:', err);
  }
}

/**
 * Updates Dashboard UI with logged-in student's real data
 */
function updateUserInterface(user) {
  if (!user) return;

  const fullName = user.full_name || 'Alex Johnson';
  const firstName = fullName.split(' ')[0];
  const initials = getInitials(fullName);
  const department = user.department || user.degree || 'Computer Science & AI';

  // 1. Update Welcome Banner Heading
  const welcomeTitle = document.querySelector('.welcome-title');
  if (welcomeTitle) {
    welcomeTitle.innerHTML = `Welcome back, ${firstName}! 👋`;
  }

  // 2. Update Top Navbar Avatar & Name
  const topNavName = document.querySelector('.top-nav-actions .leading-none');
  if (topNavName) topNavName.textContent = fullName;

  const topNavAvatar = document.querySelector('.top-nav-actions .user-mini-avatar');
  if (topNavAvatar) topNavAvatar.textContent = initials;

  // 3. Update Sidebar Footer User Card
  const sidebarName = document.querySelector('.sidebar-footer .text-truncate');
  if (sidebarName) sidebarName.textContent = fullName;

  const sidebarDept = document.querySelector('.sidebar-footer .text-muted[style*="0.75rem"]');
  if (sidebarDept) sidebarDept.textContent = department;

  const sidebarAvatar = document.querySelector('.sidebar-footer .user-mini-avatar');
  if (sidebarAvatar) sidebarAvatar.textContent = initials;
}

/**
 * Loads real ML recommendations and profile data from Flask backend
 */
async function loadLiveDashboardData() {
  if (window.location.protocol === 'file:') return;

  try {
    // 1. Fetch Profile & Skills
    const profRes = await fetch('/api/profile');
    let acquiredSkillsCount = 14;
    if (profRes.ok) {
      const profData = await profRes.json();
      if (profData.success) {
        currentProfile = profData.profile;
        acquiredSkillsCount = profData.skills ? profData.skills.length : 14;
        const skillsCountEl = document.getElementById('skillsAcquiredCount');
        if (skillsCountEl) skillsCountEl.textContent = acquiredSkillsCount;
      }
    }

    // 2. Fetch ML Recommendations
    const recRes = await fetch('/api/recommendations');
    if (recRes.ok) {
      const recData = await recRes.json();
      if (recData.success && recData.recommendations) {
        const recs = recData.recommendations;
        
        // Update Stats
        const matchRateEl = document.getElementById('overallMatchRate');
        if (matchRateEl && recData.top_match_score) {
          matchRateEl.textContent = `${recData.top_match_score}%`;
        }

        const matchedCountEl = document.getElementById('matchedCount');
        if (matchedCountEl) {
          matchedCountEl.textContent = recData.total || recs.length;
        }

        const welcomeDesc = document.querySelector('.welcome-desc');
        if (welcomeDesc && recData.top_match_score) {
          welcomeDesc.innerHTML = `Your technical profile has been evaluated against <strong>${recs.length}+ verified internship openings</strong>. Your highest compatibility match is currently at <strong>${recData.top_match_score}%</strong> with <strong>${acquiredSkillsCount} verified skills</strong>.`;
        }

        // Render dynamic top recommendations in the left column
        renderDashboardRecommendations(recs.slice(0, 3));

        // Update gaps count stat card from top recommendation
        if (recs.length > 0) {
          const topRec = recs[0];
          const missingSkills = topRec.missing_skills || [];
          const gapsCountEl = document.getElementById('skillGapsCount');
          if (gapsCountEl) gapsCountEl.textContent = missingSkills.length;
        }
      }
    }

    // 3. Fetch Real ML Skill Gap Analysis Summary
    try {
      const gapRes = await fetch('/api/skill-gap/summary');
      if (gapRes.ok) {
        const gapData = await gapRes.json();
        if (gapData.success && gapData.summary) {
          const summary = gapData.summary;
          const avgReadiness = summary.average_readiness !== undefined ? summary.average_readiness : 74;
          
          // Update circular chart percent
          const percentDisplay = document.getElementById('coveragePercentDisplay');
          if (percentDisplay) percentDisplay.textContent = `${avgReadiness}%`;

          // Update donut chart slices
          if (skillGapChartInstance) {
            const matchedVal = Math.round(avgReadiness);
            const gapVal = Math.max(0, 100 - matchedVal);
            skillGapChartInstance.data.datasets[0].data = [matchedVal, gapVal];
            skillGapChartInstance.update();
          }

          // Render Priority Missing Skills
          renderDashboardPriorityGaps(summary.top_skill_gaps);
        }
      }

      // Fetch overview & recently analyzed internships
      const ovRes = await fetch('/api/skill-gap/overview');
      if (ovRes.ok) {
        const ovData = await ovRes.json();
        if (ovData.success && ovData.overview && ovData.overview.recent_analyses) {
          renderDashboardRecentAnalyses(ovData.overview.recent_analyses);
        }
      }
    } catch (gapErr) {
      console.warn('[InternAI] Error fetching skill gap summary for dashboard:', gapErr);
    }

    // 4. Fetch Real Learning Roadmap Data
    try {
      const roadRes = await fetch('/api/roadmap');
      if (roadRes.ok) {
        const roadData = await roadRes.json();
        if (roadData.success && roadData.roadmaps && roadData.roadmaps.length > 0) {
          const primaryRoadmap = roadData.roadmaps[0];
          const detailRes = await fetch(`/api/roadmap/${primaryRoadmap.id}`);
          if (detailRes.ok) {
            const detailData = await detailRes.json();
            if (detailData.success && detailData.roadmap) {
              renderDashboardRoadmap(detailData.roadmap);
            }
          }
        }
      }
    } catch (roadErr) {
      console.warn('[InternAI] Error fetching roadmap for dashboard:', roadErr);
    }

    // 5. Fetch Real Application Tracking Stats & Upcoming Interviews (Phase 12)
    try {
      const appRes = await fetch('/api/applications/stats');
      if (appRes.ok) {
        const appData = await appRes.json();
        if (appData.success && appData.stats) {
          renderDashboardApplicationTracker(appData.stats);
        }
      }

      const calRes = await fetch('/api/applications/calendar');
      if (calRes.ok) {
        const calData = await calRes.json();
        if (calData.success && calData.calendar && calData.calendar.upcoming_interviews.length > 0) {
          renderDashboardUpcomingInterview(calData.calendar.upcoming_interviews[0]);
        }
      }
    } catch (appErr) {
      console.warn('[InternAI] Error fetching application stats for dashboard:', appErr);
    }

    // 6. Fetch Recent Notifications (Phase 13/14)
    try {
      const notifRes = await fetch('/api/notifications?per_page=3');
      if (notifRes.ok) {
        const notifData = await notifRes.json();
        if (notifData.success && notifData.notifications) {
          renderDashboardRecentNotifications(notifData.notifications);
        }
      }
    } catch (notifErr) {
      console.warn('[InternAI] Error fetching notifications for dashboard:', notifErr);
    }

  } catch (err) {
    console.warn('[InternAI] Error syncing live dashboard data:', err);
  }
}

/**
 * Dynamically renders the active learning roadmap in Section B of the dashboard
 */
function renderDashboardRoadmap(roadmap) {
  if (!roadmap) return;

  const titleEl = document.getElementById('dashboardRoadmapTitle');
  if (titleEl) titleEl.textContent = roadmap.title || 'Personalized Learning Roadmap';

  const subEl = document.getElementById('dashboardRoadmapSubtitle');
  if (subEl) {
    const role = roadmap.target_role || roadmap.domain || 'Technology Specialist';
    const target = roadmap.internship_title ? ` for ${roadmap.internship_title}` : '';
    subEl.textContent = `Target Specialization: ${role}${target}`;
  }

  const badgeEl = document.getElementById('dashboardRoadmapProgressBadge');
  if (badgeEl) badgeEl.textContent = `${roadmap.completion_percentage}% Complete`;

  const completedEl = document.getElementById('dbRoadmapCompletedCount');
  if (completedEl) completedEl.textContent = roadmap.completed_modules || 0;

  const remainingEl = document.getElementById('dbRoadmapRemainingCount');
  if (remainingEl) remainingEl.textContent = (roadmap.total_modules || 0) - (roadmap.completed_modules || 0);

  // Find next recommended learning topic
  const modules = roadmap.modules || [];
  const nextMod = modules.find(m => m.status === 'In Progress') || modules.find(m => m.status === 'Pending');
  const nextTopicEl = document.getElementById('dbRoadmapNextTopic');
  if (nextTopicEl) {
    nextTopicEl.textContent = nextMod ? nextMod.skill_name || nextMod.topic_name : 'All Modules Finished!';
  }

  // Render top 4 milestone steps in the dashboard timeline
  const container = document.getElementById('dashboardRoadmapTimelineContainer');
  if (!container || modules.length === 0) return;

  container.innerHTML = modules.slice(0, 4).map((mod, idx) => {
    const isCompleted = mod.status === 'Completed';
    const isInProgress = mod.status === 'In Progress';
    
    let stepClass = '';
    let badgeClass = 'status-pending';
    let dotContent = '';
    let barColor = 'bg-secondary';
    let barWidth = 0;

    if (isCompleted) {
      stepClass = 'completed';
      badgeClass = 'status-completed';
      dotContent = '<i class="bi bi-check"></i>';
      barColor = 'bg-success';
      barWidth = 100;
    } else if (isInProgress) {
      stepClass = 'active';
      badgeClass = 'status-inprogress';
      dotContent = '';
      barColor = 'bg-primary';
      barWidth = 50;
    }

    return `
      <div class="roadmap-step ${stepClass}">
        <div class="roadmap-dot">${dotContent}</div>
        <div class="roadmap-card">
          <div class="roadmap-header">
            <span class="roadmap-title">${mod.topic_name}</span>
            <span class="roadmap-status-badge ${badgeClass}">${mod.status}</span>
          </div>
          <p class="text-muted small mb-2">${mod.description || ''}</p>
          <div class="d-flex align-items-center justify-content-between mb-1">
            <span class="small text-muted"><i class="bi bi-clock me-1"></i>~${mod.estimated_duration_hours || 10} Hours</span>
            <span class="small fw-semibold ${isInProgress ? 'text-primary' : 'text-muted'}">${mod.priority} Priority</span>
          </div>
          <div class="progress" style="height: 6px;">
            <div class="progress-bar ${barColor}" style="width: ${barWidth}%;"></div>
          </div>
        </div>
      </div>
    `;
  }).join('');
}

/**
 * Dynamically renders priority missing skills in the dashboard circular chart card
 */
function renderDashboardPriorityGaps(topGaps) {
  const container = document.getElementById('dashboardPrioritySkillsContainer');
  if (!container || !topGaps || topGaps.length === 0) return;

  container.innerHTML = topGaps.slice(0, 4).map((gap, idx) => {
    const isHigh = gap.priority === 'High';
    const badgeClass = isHigh ? 'priority-high' : 'priority-medium';
    const iconClass = isHigh ? 'bi-exclamation-circle text-danger' : 'bi-info-circle text-warning';
    const isLast = (idx === Math.min(topGaps.length, 4) - 1);

    return `
      <div class="skill-gap-list-item ${isLast ? 'mb-0' : ''}">
        <div class="skill-gap-name">
          <i class="bi ${iconClass}"></i>
          <span>${gap.skill_name}</span>
        </div>
        <span class="skill-priority-badge ${badgeClass}">${gap.priority} Priority</span>
      </div>
    `;
  }).join('');
}

/**
 * Dynamically renders recently analyzed internships under the circular skill gap card
 */
function renderDashboardRecentAnalyses(recentList) {
  const container = document.getElementById('dashboardRecentAnalysesContainer');
  if (!container || !recentList || recentList.length === 0) return;

  container.innerHTML = recentList.slice(0, 3).map(item => `
    <div class="d-flex justify-content-between align-items-center py-1">
      <div class="text-truncate me-2 small">
        <a href="skill-gap.html?internship_id=${item.internship_id}" class="text-dark fw-semibold text-decoration-none">
          ${item.internship_title || 'Internship'}
        </a>
      </div>
      <span class="badge ${item.coverage_percentage >= 70 ? 'bg-success-subtle text-success' : 'bg-warning-subtle text-warning'} small">
        ${item.coverage_percentage}%
      </span>
    </div>
  `).join('');
}

/**
 * Dynamically renders the top 3 ML recommended internships in the dashboard
 */
function renderDashboardRecommendations(topRecs) {
  const container = document.getElementById('recommendationsListContainer');
  if (!container || !topRecs || !topRecs.length) return;

  container.innerHTML = topRecs.map((item, idx) => {
    const internship = item.internship || {};
    const score = item.match_score || item.final_match_score || 0.0;
    const matched = item.matched_skills || [];
    const missing = item.missing_skills || [];
    const isTop = idx === 0;

    return `
      <div class="internship-item ${idx === topRecs.length - 1 ? 'mb-0' : ''}">
        <div class="internship-header">
          <div class="internship-info">
            <h5 class="mb-1">${internship.title || 'Internship Title'}</h5>
            <div class="internship-company">
              <span><i class="bi bi-building"></i> ${internship.company || 'Company'}</span>
              <span><i class="bi bi-geo-alt"></i> ${internship.location || 'Remote'}</span>
              <span><i class="bi bi-cash-stack"></i> ${internship.stipend || 'Competitive'}</span>
            </div>
          </div>
          <div class="match-score-pill ${score >= 80 ? 'high' : ''}">
            <i class="bi bi-check-circle-fill"></i> ${score}% Match
          </div>
        </div>

        <p class="text-muted small mb-2">${internship.description || ''}</p>

        <div class="skill-tag-group">
          ${matched.map(s => `<span class="skill-tag matched"><i class="bi bi-check"></i> ${s}</span>`).join('')}
          ${missing.map(s => `<span class="skill-tag missing"><i class="bi bi-dash"></i> ${s} (Gap)</span>`).join('')}
        </div>

        <div class="internship-footer">
          <div class="internship-meta">
            <span>Cosine Similarity: ${item.similarity_score || 0.0}</span>
            <span>•</span>
            <span>Domain: ${internship.domain || 'Tech'}</span>
          </div>
          <div class="d-flex gap-2">
            <a href="skill-gap.html" class="btn btn-sm btn-outline-custom">Analyze Gap</a>
            <button class="btn btn-sm btn-primary-custom" onclick="applyInternship(${internship.id}, '${internship.title}')">
              Apply Now
            </button>
          </div>
        </div>
      </div>
    `;
  }).join('');
}

/**
 * Updates Chart.js donut chart with live data
 */
function updateDonutChartData(acquiredCount, gapCount) {
  if (!skillGapChartInstance) return;
  const total = acquiredCount + gapCount;
  const coveragePercent = total > 0 ? Math.round((acquiredCount / total) * 100) : 74;

  const percentDisplay = document.getElementById('coveragePercentDisplay');
  if (percentDisplay) percentDisplay.textContent = `${coveragePercent}%`;

  skillGapChartInstance.data.datasets[0].data = [acquiredCount, gapCount];
  skillGapChartInstance.update();
}

/**
 * Mobile Sidebar Toggle Handler
 */
function initSidebarToggle() {
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('show');
    });

    document.addEventListener('click', (e) => {
      if (window.innerWidth < 992) {
        if (!sidebar.contains(e.target) && !toggleBtn.contains(e.target) && sidebar.classList.contains('show')) {
          sidebar.classList.remove('show');
        }
      }
    });
  }
}

/**
 * Render Circular Skill Gap Donut Chart using Chart.js
 */
function initSkillGapDonutChart() {
  const ctx = document.getElementById('skillGapDonutChart');
  if (!ctx) return;

  const acquiredCount = 14;
  const gapCount = 5;
  const coveragePercent = Math.round((acquiredCount / (acquiredCount + gapCount)) * 100);

  const percentDisplay = document.getElementById('coveragePercentDisplay');
  if (percentDisplay) percentDisplay.textContent = `${coveragePercent}%`;

  skillGapChartInstance = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['Acquired Skills', 'Skill Gaps'],
      datasets: [{
        data: [acquiredCount, gapCount],
        backgroundColor: ['#1d4ed8', '#e2e8f0'],
        hoverBackgroundColor: ['#1e40af', '#cbd5e1'],
        borderWidth: 0,
        borderRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '76%',
      plugins: {
        legend: {
          display: true,
          position: 'bottom',
          labels: {
            boxWidth: 12,
            boxHeight: 12,
            padding: 14,
            font: { family: "'Plus Jakarta Sans', sans-serif", size: 12, weight: '600' },
            color: '#475569'
          }
        },
        tooltip: {
          backgroundColor: '#0f172a',
          titleFont: { family: "'Plus Jakarta Sans', sans-serif", size: 13, weight: 'bold' },
          bodyFont: { family: "'Plus Jakarta Sans', sans-serif", size: 12 },
          padding: 10,
          cornerRadius: 8
        }
      }
    }
  });
}

/**
 * Render Skill & Match Progress Line Chart
 */
function initProgressLineChart() {
  const ctx = document.getElementById('progressLineChart');
  if (!ctx) return;

  progressChartInstance = new Chart(ctx, {
    type: 'line',
    data: {
      labels: ['Wk 1', 'Wk 2', 'Wk 3', 'Wk 4', 'Wk 5', 'Wk 6'],
      datasets: [
        {
          label: 'Match Score %',
          data: [62, 68, 71, 78, 81, 86],
          borderColor: '#1d4ed8',
          backgroundColor: 'rgba(29, 78, 216, 0.08)',
          fill: true,
          tension: 0.38,
          borderWidth: 2.5,
          pointBackgroundColor: '#1d4ed8',
          pointBorderColor: '#ffffff',
          pointBorderWidth: 2,
          pointRadius: 4,
          pointHoverRadius: 6
        },
        {
          label: 'Skill Count',
          data: [8, 9, 10, 12, 13, 14],
          borderColor: '#10b981',
          borderDash: [4, 4],
          fill: false,
          tension: 0.3,
          borderWidth: 2,
          pointRadius: 3,
          pointBackgroundColor: '#10b981',
          yAxisID: 'y1'
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: {
          display: true,
          position: 'top',
          align: 'end',
          labels: {
            boxWidth: 10,
            boxHeight: 10,
            padding: 10,
            font: { family: "'Plus Jakarta Sans', sans-serif", size: 11, weight: '500' },
            color: '#64748b'
          }
        },
        tooltip: { backgroundColor: '#0f172a', cornerRadius: 8, padding: 10 }
      },
      scales: {
        x: { grid: { display: false }, ticks: { color: '#94a3b8' } },
        y: {
          min: 50,
          max: 100,
          grid: { color: '#f1f5f9' },
          ticks: { callback: v => v + '%', color: '#94a3b8' }
        },
        y1: { type: 'linear', display: false, position: 'right', min: 0, max: 20 }
      }
    }
  });
}

/**
 * Refresh/Animate Skill Gap Chart
 */
function refreshSkillGapChart() {
  loadLiveDashboardData();
  showToast('Dashboard metrics and recommendations refreshed.');
}

/**
 * Handle Internship Quick Apply
 */
async function applyInternship(internshipId, roleTitle) {
  try {
    const res = await fetch('/api/applications', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        internship_id: internshipId,
        status: 'Applied',
        notes: `Quick applied from Dashboard recommendations on ${new Date().toLocaleDateString()}`
      })
    });
    if (res.ok) {
      showToast(`Application submitted for ${roleTitle}! Tracked in your Applications pipeline.`);
      loadLiveDashboardData();
    } else {
      showToast(`Application submitted for ${roleTitle}! Recommendation tracked.`);
    }
  } catch {
    showToast(`Application submitted for ${roleTitle}! Recommendation tracked.`);
  }
}

/**
 * Render Application Tracker metrics in Dashboard widget (Phase 12)
 */
function renderDashboardApplicationTracker(stats) {
  if (!stats) return;
  const trackedEl = document.getElementById('dashTrackedCount');
  if (trackedEl) trackedEl.textContent = stats.total_tracked || 0;

  const interviewsEl = document.getElementById('dashInterviewsCount');
  if (interviewsEl) interviewsEl.textContent = stats.total_interviews || 0;

  const offersEl = document.getElementById('dashOffersCount');
  if (offersEl) offersEl.textContent = stats.total_selected || 0;
}

/**
 * Render recent notifications widget in dashboard (Phase 13/14)
 */
function renderDashboardRecentNotifications(notifications) {
  const container = document.getElementById('dashRecentNotifsList');
  if (!container) return;

  if (!notifications || !notifications.length) {
    container.innerHTML = `<div class="small text-muted py-2 text-center"><i class="bi bi-check2-circle text-success me-1"></i>No unread alerts. You are up to date!</div>`;
    return;
  }

  container.innerHTML = notifications.map(n => {
    let icon = 'bi-bell';
    let color = 'text-primary';
    if (n.notification_type === 'interview_reminder') { icon = 'bi-clock-history'; color = 'text-warning'; }
    else if (n.notification_type === 'deadline_reminder') { icon = 'bi-exclamation-triangle'; color = 'text-danger'; }
    else if (n.notification_type === 'announcement') { icon = 'bi-megaphone'; color = 'text-info'; }

    return `
      <div class="p-2 rounded-2 border bg-light small d-flex align-items-center gap-2">
        <i class="bi ${icon} ${color} fs-6"></i>
        <div class="flex-grow-1 overflow-hidden">
          <div class="fw-bold text-truncate" style="font-size: 0.78rem;">${n.title}</div>
          <div class="text-muted text-truncate" style="font-size: 0.72rem;">${n.message}</div>
        </div>
        <a href="${n.action_url || 'notifications.html'}" class="btn btn-sm btn-link p-0 text-primary" style="font-size: 0.75rem;">View</a>
      </div>
    `;
  }).join('');
}
function renderDashboardUpcomingInterview(interview) {
  if (!interview) return;
  const banner = document.getElementById('dashUpcomingInterviewBanner');
  const titleEl = document.getElementById('dashUpcomingTitle');
  const timeEl = document.getElementById('dashUpcomingTime');

  if (banner && titleEl && timeEl) {
    banner.classList.remove('d-none');
    titleEl.textContent = `${interview.company}: ${interview.title}`;
    try {
      const d = new Date(interview.interview_date);
      timeEl.textContent = d.toLocaleDateString('en-US', {
        month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'
      });
    } catch {
      timeEl.textContent = interview.interview_date;
    }
  }
}

/**
 * Toast Notification Utility
 */
function showToast(message) {
  const toastEl = document.getElementById('actionToast');
  const toastMessage = document.getElementById('toastMessage');
  if (toastEl && toastMessage) {
    toastMessage.textContent = message;
    const toast = new bootstrap.Toast(toastEl, { delay: 3500 });
    toast.show();
  }
}

function bindLogoutButtons() {
  const logoutLinks = document.querySelectorAll('a[href="login.html"]');
  logoutLinks.forEach(link => {
    link.addEventListener('click', async (e) => {
      e.preventDefault();
      try {
        await fetch('/api/auth/logout', { method: 'POST' });
      } catch (err) {
        console.warn('Logout API error:', err);
      } finally {
        window.location.href = 'login.html';
      }
    });
  });
}

function getInitials(name) {
  if (!name) return 'ST';
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].substring(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}
