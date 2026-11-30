/**
 * InternAI - Global Top Navbar Notifications Bell Dropdown
 * Automatically activates on every dashboard and student page,
 * polling unread notification counts and rendering dynamic quick-glance dropdown.
 */

document.addEventListener('DOMContentLoaded', () => {
  initNavbarNotificationBell();
  initGlobalMobileSidebar();
});

function initGlobalMobileSidebar() {
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar') || document.querySelector('.sidebar');
  if (!toggleBtn || !sidebar) return;

  // Avoid duplicate listeners if a page script already bound it
  if (toggleBtn.dataset.sidebarBound === 'true') return;
  toggleBtn.dataset.sidebarBound = 'true';

  toggleBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    sidebar.classList.toggle('show');
  });

  // Close sidebar when clicking outside on mobile
  document.addEventListener('click', (e) => {
    if (window.innerWidth < 992 && sidebar.classList.contains('show')) {
      if (!sidebar.contains(e.target) && !toggleBtn.contains(e.target)) {
        sidebar.classList.remove('show');
      }
    }
  });

  // Close sidebar on Escape key
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && sidebar.classList.contains('show')) {
      sidebar.classList.remove('show');
    }
  });
}

async function initNavbarNotificationBell() {
  const bellContainer = document.querySelector('.action-btn-circle[title*="Notification"], .notification-bell-btn');
  if (!bellContainer) return;

  // Transform into dropdown
  const parent = bellContainer.parentElement;
  if (!parent) return;

  const dropdownWrapper = document.createElement('div');
  dropdownWrapper.className = 'dropdown d-inline-block';
  parent.insertBefore(dropdownWrapper, bellContainer);
  dropdownWrapper.appendChild(bellContainer);

  bellContainer.classList.add('dropdown-toggle');
  bellContainer.setAttribute('data-bs-toggle', 'dropdown');
  bellContainer.setAttribute('aria-expanded', 'false');
  bellContainer.setAttribute('style', 'cursor: pointer; position: relative;');

  // Ensure count badge exists
  let dot = bellContainer.querySelector('.notification-dot');
  if (dot) dot.remove();

  let badge = document.createElement('span');
  badge.className = 'notif-badge d-none';
  badge.id = 'headerNotifBadge';
  badge.textContent = '0';
  bellContainer.appendChild(badge);

  // Dropdown Menu Container
  const menu = document.createElement('div');
  menu.className = 'dropdown-menu dropdown-menu-end notification-dropdown-menu';
  menu.innerHTML = `
    <div class="notification-dropdown-header">
      <span class="fw-bold small text-dark"><i class="bi bi-bell text-primary me-1"></i> Notifications</span>
      <button class="btn btn-link btn-sm text-decoration-none text-primary p-0 small" id="headerMarkAllReadBtn">
        Mark all read
      </button>
    </div>
    <div class="notification-dropdown-list" id="headerNotifList">
      <div class="text-center py-4 text-muted small">
        <span class="spinner-border spinner-border-sm me-1"></span> Loading alerts...
      </div>
    </div>
    <div class="notification-dropdown-footer">
      <a href="notifications.html" class="btn btn-sm btn-link text-primary text-decoration-none fw-semibold small w-100 p-0">
        View All Notifications &rarr;
      </a>
    </div>
  `;
  dropdownWrapper.appendChild(menu);

  // Fetch initial unread count
  await refreshNavbarNotifications();

  // Wire Mark All Read button in dropdown
  const markBtn = document.getElementById('headerMarkAllReadBtn');
  if (markBtn) {
    markBtn.addEventListener('click', async (e) => {
      e.stopPropagation();
      try {
        await fetch('/api/notifications/read-all', { method: 'PATCH', credentials: 'include' });
        await refreshNavbarNotifications();
      } catch (err) {
        console.warn('Error marking all as read in header:', err);
      }
    });
  }

  // Poll every 60 seconds for fresh alerts
  setInterval(refreshNavbarNotifications, 60000);
}

async function refreshNavbarNotifications() {
  try {
    const res = await fetch('/api/notifications?per_page=5', { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.success) return;

    const unread = data.unread_count || 0;
    const badge = document.getElementById('headerNotifBadge');
    if (badge) {
      if (unread > 0) {
        badge.textContent = unread > 99 ? '99+' : unread;
        badge.classList.remove('d-none');
      } else {
        badge.classList.add('d-none');
      }
    }

    const list = document.getElementById('headerNotifList');
    if (!list) return;

    const notifs = data.notifications || [];
    if (!notifs.length) {
      list.innerHTML = `
        <div class="text-center py-4 text-muted small">
          <i class="bi bi-check2-circle text-success fs-4 d-block mb-1"></i>
          No unread alerts. You are up to date!
        </div>
      `;
      return;
    }

    list.innerHTML = notifs.map(n => {
      const icon = getHeaderNotifIcon(n.notification_type);
      const unreadClass = !n.is_read ? 'unread' : '';
      const action = n.action_url || 'notifications.html';

      return `
        <a href="${action}" class="dropdown-notif-item ${unreadClass}">
          <div class="notif-icon-box" style="width: 32px; height: 32px; font-size: 0.95rem;">
            <i class="bi ${icon}"></i>
          </div>
          <div class="flex-grow-1 overflow-hidden">
            <div class="fw-semibold text-truncate small text-dark">${escapeHtml(n.title)}</div>
            <div class="text-muted text-truncate small" style="font-size: 0.72rem;">${escapeHtml(n.message)}</div>
            <div class="text-muted small mt-1" style="font-size: 0.68rem;">${formatHeaderTime(n.created_at)}</div>
          </div>
        </a>
      `;
    }).join('');

  } catch (err) {
    // Non-blocking in background
  }
}

function getHeaderNotifIcon(type) {
  switch (type) {
    case 'application_created':
    case 'application_status': return 'bi-send text-primary';
    case 'interview_reminder': return 'bi-clock-history text-warning';
    case 'deadline_reminder': return 'bi-exclamation-triangle text-danger';
    case 'roadmap_reminder':
    case 'module_completed': return 'bi-signpost-split text-purple';
    case 'announcement': return 'bi-megaphone text-info';
    default: return 'bi-bell text-secondary';
  }
}

function formatHeaderTime(isoStr) {
  if (!isoStr) return '';
  try {
    const d = new Date(isoStr);
    const now = new Date();
    const diff = Math.floor((now - d) / 1000);
    if (diff < 60) return 'Just now';
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  } catch {
    return isoStr;
  }
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}
