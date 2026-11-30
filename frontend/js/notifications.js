/**
 * InternAI - Smart Notification Center JavaScript Client
 * Manages notification feed rendering, real-time unread badges,
 * filter tabs, preferences synchronization, and alert actions.
 */

// Global State
let currentUser = null;
let currentFilterType = 'all';
let isUnreadOnly = false;
let currentPage = 1;
let totalPages = 1;

document.addEventListener('DOMContentLoaded', async () => {
  // Mobile sidebar toggle
  const sidebarToggle = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener('click', () => {
      sidebar.classList.toggle('show');
    });
  }

  // Auth verification
  const ok = await verifyAuthSession();
  if (!ok) return;

  setupEventListeners();

  await Promise.all([
    loadPreferencesAndMailStatus(),
    loadNotifications()
  ]);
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
    updateUserInterface(currentUser);
    return true;
  } catch (err) {
    console.error('Session verification failed:', err);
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
  if (greetingEl) greetingEl.textContent = `Notification Feed for ${fullName}`;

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
// 2. Event Listeners
// =============================================================================
function setupEventListeners() {
  // Filter pills
  const pills = document.querySelectorAll('.notif-filter-pill');
  pills.forEach(pill => {
    pill.addEventListener('click', () => {
      pills.forEach(p => p.classList.remove('active'));
      pill.classList.add('active');
      const val = pill.getAttribute('data-type');
      if (val === 'unread') {
        currentFilterType = 'all';
        isUnreadOnly = true;
      } else {
        currentFilterType = val;
        isUnreadOnly = false;
      }
      currentPage = 1;
      loadNotifications();
    });
  });

  // Mark all read header button
  const markAllBtn = document.getElementById('markAllReadHeaderBtn');
  if (markAllBtn) {
    markAllBtn.addEventListener('click', handleMarkAllRead);
  }

  // Manual Scan button
  const scanBtn = document.getElementById('triggerScanBtn');
  if (scanBtn) {
    scanBtn.addEventListener('click', handleManualScan);
  }

  // Preferences Form
  const prefForm = document.getElementById('preferencesForm');
  if (prefForm) {
    prefForm.addEventListener('submit', handleSavePreferences);
  }

  // Pagination
  const prevBtn = document.getElementById('prevPageBtn');
  const nextBtn = document.getElementById('nextPageBtn');
  if (prevBtn) {
    prevBtn.addEventListener('click', () => {
      if (currentPage > 1) {
        currentPage--;
        loadNotifications();
      }
    });
  }
  if (nextBtn) {
    nextBtn.addEventListener('click', () => {
      if (currentPage < totalPages) {
        currentPage++;
        loadNotifications();
      }
    });
  }
}

// =============================================================================
// 3. Load & Render Notifications
// =============================================================================
async function loadNotifications() {
  const spinner = document.getElementById('notificationsLoadingSpinner');
  const emptyState = document.getElementById('emptyNotificationsState');
  const container = document.getElementById('notificationsListContainer');

  if (spinner) spinner.classList.remove('d-none');
  if (emptyState) emptyState.classList.add('d-none');
  if (container) container.classList.add('d-none');

  try {
    const url = new URL('/api/notifications', window.location.origin);
    url.searchParams.append('type', currentFilterType);
    if (isUnreadOnly) url.searchParams.append('unread_only', 'true');
    url.searchParams.append('page', currentPage);
    url.searchParams.append('per_page', 12);

    const res = await fetch(url.toString(), { credentials: 'include' });
    if (!res.ok) throw new Error('API returned ' + res.status);

    const data = await res.json();
    if (spinner) spinner.classList.add('d-none');

    // Update banner & metric counters
    setElementText('statTotalNotifications', data.total || 0);
    setElementText('statUnreadCount', data.unread_count || 0);

    if (!data.success || !data.notifications || data.notifications.length === 0) {
      if (emptyState) emptyState.classList.remove('d-none');
      updatePagination(0, 0, 1, 1);
      return;
    }

    if (container) {
      container.classList.remove('d-none');
      container.innerHTML = renderNotificationsHtml(data.notifications);
    }

    updatePagination(data.total, data.notifications.length, data.page, data.pages);
    updateCategoryMetricCards(data.notifications);

  } catch (err) {
    console.error('Failed to load notifications:', err);
    if (spinner) spinner.classList.add('d-none');
    if (emptyState) emptyState.classList.remove('d-none');
  }
}

function renderNotificationsHtml(notifications) {
  return notifications.map(n => {
    const typeMeta = getNotificationMeta(n.notification_type);
    const unreadClass = !n.is_read ? 'unread' : '';
    const dateFormatted = formatTimestamp(n.created_at);

    return `
      <div class="notif-card ${unreadClass}" id="notif-card-${n.id}">
        <div class="d-flex align-items-start gap-3">
          
          <!-- Category Icon Box -->
          <div class="notif-icon-box ${typeMeta.bgClass}">
            <i class="bi ${typeMeta.icon}"></i>
          </div>

          <!-- Notification Content -->
          <div class="flex-grow-1 overflow-hidden">
            <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-1">
              <div class="d-flex align-items-center gap-2">
                ${!n.is_read ? '<span class="unread-dot" title="Unread"></span>' : ''}
                <h6 class="fw-bold mb-0 text-dark">${escapeHtml(n.title)}</h6>
                <span class="badge ${typeMeta.badgeClass} small" style="font-size: 0.68rem;">
                  ${typeMeta.label}
                </span>
              </div>
              <span class="text-muted small" style="font-size: 0.75rem;">
                <i class="bi bi-clock me-1"></i> ${dateFormatted}
              </span>
            </div>

            <p class="text-secondary small mb-2" style="line-height: 1.5;">
              ${escapeHtml(n.message)}
            </p>

            <!-- Actions Footer -->
            <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 pt-1 border-top">
              <div>
                ${n.action_url ? `
                  <a href="${n.action_url}" class="btn btn-sm btn-outline-custom py-1 px-2 small">
                    <i class="bi bi-box-arrow-up-right me-1"></i> Open Details
                  </a>
                ` : ''}
              </div>

              <div class="d-flex align-items-center gap-2">
                ${!n.is_read ? `
                  <button class="btn btn-sm btn-link text-decoration-none text-primary p-0 small" onclick="markSingleAsRead(${n.id})">
                    <i class="bi bi-check2 me-1"></i> Mark as read
                  </button>
                  <span class="text-muted small">•</span>
                ` : ''}
                <button class="btn btn-sm btn-link text-decoration-none text-muted p-0 small" onclick="deleteSingleNotification(${n.id})" title="Delete alert">
                  <i class="bi bi-trash"></i>
                </button>
              </div>
            </div>

          </div>

        </div>
      </div>
    `;
  }).join('');
}

function updateCategoryMetricCards(notifications) {
  let appCount = 0;
  let interviewCount = 0;
  let deadlineCount = 0;
  let roadmapCount = 0;

  notifications.forEach(n => {
    if (n.notification_type in ['application_created', 'application_status']) appCount++;
    else if (n.notification_type === 'interview_reminder') interviewCount++;
    else if (n.notification_type === 'deadline_reminder') deadlineCount++;
    else if (['roadmap_reminder', 'module_completed', 'roadmap_completed'].includes(n.notification_type)) roadmapCount++;
  });

  setElementText('metricAppNotifs', appCount);
  setElementText('metricInterviewNotifs', interviewCount);
  setElementText('metricDeadlineNotifs', deadlineCount);
  setElementText('metricRoadmapNotifs', roadmapCount);
}

// =============================================================================
// 4. Mark as Read, Mark All, and Delete
// =============================================================================
async function markSingleAsRead(id) {
  try {
    const res = await fetch(`/api/notifications/${id}/read`, {
      method: 'PATCH',
      credentials: 'include'
    });
    const json = await res.json();
    if (json.success) {
      const card = document.getElementById(`notif-card-${id}`);
      if (card) {
        card.classList.remove('unread');
        const dot = card.querySelector('.unread-dot');
        if (dot) dot.remove();
      }
      setElementText('statUnreadCount', json.unread_count || 0);
      showToast('Notification marked as read.');
    }
  } catch (err) {
    console.error('Error marking as read:', err);
  }
}

async function handleMarkAllRead() {
  const btn = document.getElementById('markAllReadHeaderBtn');
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Updating...`;

  try {
    const res = await fetch('/api/notifications/read-all', {
      method: 'PATCH',
      credentials: 'include'
    });
    const json = await res.json();
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-check2-all me-1"></i> Mark All as Read`;

    if (json.success) {
      showToast(`Marked ${json.updated_count} notification(s) as read.`);
      loadNotifications();
    }
  } catch (err) {
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-check2-all me-1"></i> Mark All as Read`;
    console.error('Error in mark all as read:', err);
  }
}

async function deleteSingleNotification(id) {
  try {
    const res = await fetch(`/api/notifications/${id}`, {
      method: 'DELETE',
      credentials: 'include'
    });
    const json = await res.json();
    if (json.success) {
      const card = document.getElementById(`notif-card-${id}`);
      if (card) card.remove();
      setElementText('statUnreadCount', json.unread_count || 0);
      showToast('Notification deleted.');
    }
  } catch (err) {
    console.error('Error deleting notification:', err);
  }
}

async function handleManualScan() {
  const btn = document.getElementById('triggerScanBtn');
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Scanning...`;

  try {
    const res = await fetch('/api/notifications/run-checks', {
      method: 'POST',
      credentials: 'include'
    });
    const json = await res.json();
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-arrow-repeat me-1"></i> Scan Now`;

    if (json.success) {
      const dispatched = json.stats?.total_alerts_dispatched || 0;
      showToast(`Scan complete: ${dispatched} new reminder alerts evaluated.`);
      loadNotifications();
    }
  } catch (err) {
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-arrow-repeat me-1"></i> Scan Now`;
    console.error('Manual scan failed:', err);
  }
}

// =============================================================================
// 5. Preferences & SMTP Server Status
// =============================================================================
async function loadPreferencesAndMailStatus() {
  try {
    const res = await fetch('/api/notifications/preferences', { credentials: 'include' });
    if (!res.ok) return;
    const json = await res.json();
    if (!json.success) return;

    const p = json.preferences;
    setChecked('prefInApp', p.in_app_enabled);
    setChecked('prefEmail', p.email_enabled);
    setChecked('prefInterviews', p.interview_reminders);
    setChecked('prefDeadlines', p.deadline_reminders);
    setChecked('prefRoadmap', p.learning_reminders);
    setChecked('prefRecommendations', p.recommendation_alerts);

    // Update SMTP Status callout
    const status = json.mail_status;
    const calloutDesc = document.getElementById('smtpStatusDesc');
    const calloutTitle = document.getElementById('smtpStatusTitle');
    if (calloutDesc && status) {
      if (status.configured) {
        calloutTitle.innerHTML = `<i class="bi bi-check-circle-fill text-success"></i> SMTP Server Connected (${status.server}:${status.port})`;
        calloutDesc.textContent = `Transactional email dispatch is active via ${status.sender}.`;
      } else {
        calloutTitle.innerHTML = `<i class="bi bi-info-circle-fill text-warning"></i> SMTP Server Not Configured`;
        calloutDesc.textContent = `Email credentials (MAIL_SERVER/MAIL_USERNAME/MAIL_PASSWORD) are not set in the environment. In-app alerts remain 100% functional.`;
      }
    }
  } catch (err) {
    console.error('Failed to load preferences:', err);
  }
}

async function handleSavePreferences(e) {
  e.preventDefault();
  const btn = document.getElementById('savePreferencesBtn');
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Saving...`;

  const payload = {
    in_app_enabled: document.getElementById('prefInApp').checked,
    email_enabled: document.getElementById('prefEmail').checked,
    interview_reminders: document.getElementById('prefInterviews').checked,
    deadline_reminders: document.getElementById('prefDeadlines').checked,
    learning_reminders: document.getElementById('prefRoadmap').checked,
    recommendation_alerts: document.getElementById('prefRecommendations').checked
  };

  try {
    const res = await fetch('/api/notifications/preferences', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify(payload)
    });
    const json = await res.json();
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-check2 me-1"></i> Save Preferences`;

    if (json.success) {
      showToast('Notification preferences successfully saved.');
      const modalEl = document.getElementById('preferencesModal');
      const modal = bootstrap.Modal.getInstance(modalEl);
      if (modal) modal.hide();
    } else {
      showToast(json.error || 'Failed to save preferences', true);
    }
  } catch (err) {
    btn.disabled = false;
    btn.innerHTML = `<i class="bi bi-check2 me-1"></i> Save Preferences`;
    console.error('Error saving preferences:', err);
    showToast('Network error saving preferences.', true);
  }
}

// =============================================================================
// 6. Helpers & Metadata
// =============================================================================
function getNotificationMeta(type) {
  switch (type) {
    case 'application_created':
    case 'application_status':
      return {
        label: 'Application',
        icon: 'bi-send-check',
        bgClass: 'notif-icon-blue',
        badgeClass: 'bg-primary'
      };
    case 'interview_reminder':
      return {
        label: 'Interview Round',
        icon: 'bi-calendar-event',
        bgClass: 'notif-icon-amber',
        badgeClass: 'bg-warning text-dark'
      };
    case 'deadline_reminder':
      return {
        label: 'Deadline Alert',
        icon: 'bi-exclamation-triangle',
        bgClass: 'notif-icon-rose',
        badgeClass: 'bg-danger'
      };
    case 'roadmap_reminder':
    case 'module_completed':
    case 'roadmap_completed':
      return {
        label: 'Learning Roadmap',
        icon: 'bi-signpost-split',
        bgClass: 'notif-icon-purple',
        badgeClass: 'bg-purple text-white'
      };
    case 'recommendation':
      return {
        label: 'Match Alert',
        icon: 'bi-stars',
        bgClass: 'notif-icon-green',
        badgeClass: 'bg-success'
      };
    case 'announcement':
      return {
        label: 'Admin Announcement',
        icon: 'bi-megaphone',
        bgClass: 'notif-icon-cyan',
        badgeClass: 'bg-info text-dark'
      };
    default:
      return {
        label: 'Notification',
        icon: 'bi-bell',
        bgClass: 'notif-icon-blue',
        badgeClass: 'bg-secondary'
      };
  }
}

function updatePagination(total, count, page, pages) {
  currentPage = page;
  totalPages = pages || 1;

  const info = document.getElementById('paginationInfo');
  if (info) {
    info.textContent = total > 0 ? `Showing page ${page} of ${totalPages} (${total} total alerts)` : 'Showing 0 notifications';
  }

  const prevBtn = document.getElementById('prevPageBtn');
  const nextBtn = document.getElementById('nextPageBtn');
  if (prevBtn) prevBtn.disabled = page <= 1;
  if (nextBtn) nextBtn.disabled = page >= totalPages;
}

function formatTimestamp(isoStr) {
  if (!isoStr) return '';
  try {
    const d = new Date(isoStr);
    const now = new Date();
    const diffSec = Math.floor((now - d) / 1000);

    if (diffSec < 60) return 'Just now';
    if (diffSec < 3600) return `${Math.floor(diffSec / 60)}m ago`;
    if (diffSec < 86400) return `${Math.floor(diffSec / 3600)}h ago`;
    if (diffSec < 604800) return `${Math.floor(diffSec / 86400)}d ago`;

    return d.toLocaleDateString('en-US', {
      month: 'short', day: 'numeric',
      hour: 'numeric', minute: '2-digit'
    });
  } catch {
    return isoStr;
  }
}

function setChecked(id, val) {
  const el = document.getElementById(id);
  if (el) el.checked = !!val;
}

function setElementText(id, text) {
  const el = document.getElementById(id);
  if (el) el.textContent = text;
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function showToast(message, isError = false) {
  const alert = document.getElementById('notifAlert');
  if (!alert) return;

  alert.className = `alert ${isError ? 'alert-danger' : 'alert-success'} py-2 px-3 rounded-3 small mb-3`;
  alert.innerHTML = `<i class="bi ${isError ? 'bi-exclamation-triangle-fill' : 'bi-check-circle-fill'} me-2"></i> ${message}`;
  alert.classList.remove('d-none');

  setTimeout(() => {
    alert.classList.add('d-none');
  }, 4000);
}
