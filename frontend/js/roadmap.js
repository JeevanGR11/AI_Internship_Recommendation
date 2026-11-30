/**
 * InternAI - Personalized AI Learning Roadmap Controller
 * Prerequisite-aware curriculum display, milestone status transitions (Pending, In Progress, Completed),
 * dynamic progress recalculation, and MySQL persistence.
 */

document.addEventListener('DOMContentLoaded', () => {
  initAuth();
  initSidebarToggle();
  loadAvailableInternshipsForModal();
  loadRoadmaps();
  bindEvents();
});

let currentUser = null;
let currentRoadmapId = null;
let currentRoadmapData = null;

/**
 * Authentication and Session Verification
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
 * Loads available internships into the Generate Roadmap modal dropdown
 */
async function loadAvailableInternshipsForModal() {
  const selectEl = document.getElementById('modalInternshipSelect');
  if (!selectEl) return;

  try {
    const res = await fetch('/api/skill-gap/internships');
    if (res.ok) {
      const data = await res.json();
      if (data.success && data.internships && data.internships.length > 0) {
        selectEl.innerHTML = '';
        data.internships.forEach(item => {
          const opt = document.createElement('option');
          opt.value = item.id;
          opt.textContent = `${item.title} - ${item.company} (${item.domain})`;
          selectEl.appendChild(opt);
        });

        // Check if query string has ?internship_id=X
        const urlParams = new URLSearchParams(window.location.search);
        const presetId = urlParams.get('internship_id');
        if (presetId && selectEl.querySelector(`option[value="${presetId}"]`)) {
          selectEl.value = presetId;
        }
        return;
      }
    }
    selectEl.innerHTML = '<option value="" disabled selected>No active internships available.</option>';
  } catch (err) {
    console.warn('[InternAI] Error fetching internships for modal:', err);
  }
}

/**
 * Loads all roadmaps for the logged-in student
 */
async function loadRoadmaps() {
  const selector = document.getElementById('roadmapSelector');
  const emptyState = document.getElementById('emptyRoadmapState');
  const content = document.getElementById('roadmapContent');

  try {
    const res = await fetch('/api/roadmap');
    if (res.ok) {
      const data = await res.json();
      if (data.success && data.roadmaps && data.roadmaps.length > 0) {
        if (emptyState) emptyState.classList.add('d-none');
        if (content) content.classList.remove('d-none');

        if (selector) {
          selector.innerHTML = '';
          data.roadmaps.forEach(r => {
            const opt = document.createElement('option');
            opt.value = r.id;
            opt.textContent = `${r.title} (${r.completion_percentage}% Done)`;
            selector.appendChild(opt);
          });

          // Check if preset internship_id matches any roadmap
          const urlParams = new URLSearchParams(window.location.search);
          const targetInternshipId = urlParams.get('internship_id');
          let matchedRoadmap = null;

          if (targetInternshipId) {
            matchedRoadmap = data.roadmaps.find(r => String(r.internship_id) === String(targetInternshipId));
          }

          if (matchedRoadmap) {
            currentRoadmapId = matchedRoadmap.id;
            selector.value = currentRoadmapId;
          } else {
            currentRoadmapId = data.roadmaps[0].id;
            selector.value = currentRoadmapId;
          }

          // Fetch full roadmap details
          fetchRoadmapDetails(currentRoadmapId);
          return;
        }
      }
    }

    // No roadmaps found
    if (emptyState) emptyState.classList.remove('d-none');
    if (content) content.classList.add('d-none');
    if (selector) selector.innerHTML = '<option value="" disabled selected>No roadmaps generated yet.</option>';

    // If URL has ?internship_id=X and no roadmap exists, auto-trigger generation!
    const urlParams = new URLSearchParams(window.location.search);
    const targetInternshipId = urlParams.get('internship_id');
    if (targetInternshipId) {
      console.info(`[InternAI] Auto-generating roadmap for target internship ID: ${targetInternshipId}`);
      generateRoadmap(targetInternshipId);
    }

  } catch (err) {
    console.error('[InternAI] Error loading roadmaps:', err);
  }
}

/**
 * Fetches full ordered module curriculum and resources for a specific roadmap
 */
async function fetchRoadmapDetails(roadmapId) {
  if (!roadmapId) return;

  const loadingEl = document.getElementById('loadingState');
  const content = document.getElementById('roadmapContent');

  if (loadingEl) loadingEl.classList.remove('d-none');
  if (content) content.classList.add('opacity-50');

  try {
    const res = await fetch(`/api/roadmap/${roadmapId}`);
    if (res.ok) {
      const data = await res.json();
      if (data.success && data.roadmap) {
        currentRoadmapData = data.roadmap;
        renderRoadmap(currentRoadmapData);
      }
    }
  } catch (err) {
    console.error('[InternAI] Error fetching roadmap details:', err);
  } finally {
    if (loadingEl) loadingEl.classList.add('d-none');
    if (content) content.classList.remove('opacity-50');
  }
}

/**
 * Renders the roadmap metrics and timeline modules
 */
function renderRoadmap(roadmap) {
  if (!roadmap) return;

  // 1. Overview & Headers
  const titleEl = document.getElementById('roadmapTitle');
  if (titleEl) titleEl.textContent = roadmap.title || 'Personalized Learning Roadmap';

  const roleBadge = document.getElementById('roadmapRoleBadge');
  if (roleBadge) roleBadge.textContent = roadmap.target_role || roadmap.domain || 'Technology Specialist';

  const metaEl = document.getElementById('roadmapInternshipMeta');
  if (metaEl) {
    const internTitle = roadmap.internship_title || 'Target Internship';
    const comp = roadmap.company ? ` &bull; ${roadmap.company}` : '';
    metaEl.innerHTML = `<strong>${internTitle}</strong>${comp}`;
  }

  // 2. Progress Tracker
  const pct = roadmap.completion_percentage !== undefined ? roadmap.completion_percentage : 0;
  const pctText = document.getElementById('completionPercentageText');
  if (pctText) pctText.textContent = `${pct}%`;

  const pBar = document.getElementById('roadmapProgressBar');
  if (pBar) {
    pBar.style.width = `${pct}%`;
    if (pct >= 100) {
      pBar.className = 'progress-bar bg-success';
    } else {
      pBar.className = 'progress-bar bg-primary';
    }
  }

  const remainingHrsEl = document.getElementById('remainingHoursDisplay');
  if (remainingHrsEl) remainingHrsEl.textContent = roadmap.estimated_remaining_hours || 0;

  const completedCountEl = document.getElementById('completedModulesCount');
  if (completedCountEl) completedCountEl.textContent = roadmap.completed_modules || 0;

  const totalCountEl = document.getElementById('totalModulesCount');
  if (totalCountEl) totalCountEl.textContent = roadmap.total_modules || 0;

  // 3. Stat counters
  const statSkills = document.getElementById('statTotalSkills');
  if (statSkills) statSkills.textContent = roadmap.total_missing_skills || (roadmap.modules ? roadmap.modules.length : 0);

  const statComp = document.getElementById('statCompletedCount');
  if (statComp) statComp.textContent = roadmap.completed_modules || 0;

  const statProg = document.getElementById('statInProgressCount');
  if (statProg) statProg.textContent = roadmap.in_progress_modules || 0;

  const statPend = document.getElementById('statPendingCount');
  if (statPend) statPend.textContent = roadmap.pending_modules || 0;

  const durBadge = document.getElementById('totalDurationBadge');
  if (durBadge) {
    const totalHrs = roadmap.estimated_total_hours || 0;
    durBadge.innerHTML = `<i class="bi bi-hourglass-split me-1"></i> Total Duration: ~${totalHrs} Hours (~${Math.ceil(totalHrs / 10)} Weeks)`;
  }

  // 4. Timeline Modules List
  renderModulesTimeline(roadmap.modules || []);
}

/**
 * Dynamically builds the vertical timeline of learning modules
 */
function renderModulesTimeline(modules) {
  const container = document.getElementById('roadmapTimelineContainer');
  if (!container) return;

  if (modules.length === 0) {
    container.innerHTML = `
      <div class="text-center py-5 text-success">
        <i class="bi bi-patch-check-fill fs-2 d-block mb-2"></i>
        <h5 class="fw-bold">No Missing Skill Gaps!</h5>
        <p class="text-muted small">You already possess all mandatory and preferred skills required for this internship opening.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = modules.map((mod, idx) => {
    const isCompleted = mod.status === 'Completed';
    const isInProgress = mod.status === 'In Progress';
    const isPending = mod.status === 'Pending';

    // Step state class
    let stepClass = '';
    let badgeClass = 'status-pending';
    let dotContent = '';

    if (isCompleted) {
      stepClass = 'completed';
      badgeClass = 'status-completed';
      dotContent = '<i class="bi bi-check"></i>';
    } else if (isInProgress) {
      stepClass = 'active';
      badgeClass = 'status-inprogress';
      dotContent = '';
    } else {
      stepClass = '';
      badgeClass = 'status-pending';
      dotContent = '';
    }

    // Priority badge class
    const isHigh = mod.priority === 'High';
    const isMed = mod.priority === 'Medium';
    const priorityBadgeClass = isHigh ? 'priority-high' : (isMed ? 'priority-medium' : 'badge-info');

    // Objectives list
    const objectives = mod.learning_objectives || [];
    const objectivesHtml = objectives.length > 0 ? `
      <div class="mb-3">
        <div class="fw-bold small text-dark mb-1"><i class="bi bi-check2-square text-primary me-1"></i>Learning Objectives:</div>
        <ul class="small text-muted mb-0 ps-3">
          ${objectives.map(obj => `<li>${obj}</li>`).join('')}
        </ul>
      </div>
    ` : '';

    // Practical exercise
    const exerciseHtml = mod.practical_exercise ? `
      <div class="p-3 bg-light rounded-3 mb-3 border">
        <div class="fw-bold small text-dark mb-1"><i class="bi bi-code-slash text-primary me-1"></i>Hands-On Practical Task:</div>
        <div class="text-muted small">${mod.practical_exercise}</div>
      </div>
    ` : '';

    // Credible resources
    const resources = mod.resources || [];
    const resourcesHtml = resources.length > 0 ? `
      <div class="mb-3">
        <div class="fw-bold small text-dark mb-1"><i class="bi bi-book text-primary me-1"></i>Curated Learning Resources:</div>
        <div class="d-flex flex-wrap gap-2">
          ${resources.map(res => `
            <a href="${res.url}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-light border small text-primary text-decoration-none py-1 px-2">
              <i class="bi bi-box-arrow-up-right me-1"></i> ${res.title}
            </a>
          `).join('')}
        </div>
      </div>
    ` : '';

    // Action button based on current status
    let actionButtons = '';
    if (isPending) {
      actionButtons = `
        <button class="btn btn-sm btn-primary-custom" onclick="updateModuleStatus(${mod.id}, 'In Progress')">
          <i class="bi bi-play-fill me-1"></i> Start Module
        </button>
      `;
    } else if (isInProgress) {
      actionButtons = `
        <div class="d-flex gap-2">
          <button class="btn btn-sm btn-success text-white" onclick="updateModuleStatus(${mod.id}, 'Completed')">
            <i class="bi bi-check2-circle me-1"></i> Mark Completed
          </button>
          <button class="btn btn-sm btn-outline-secondary" onclick="updateModuleStatus(${mod.id}, 'Pending')">
            <i class="bi bi-pause me-1"></i> Pause
          </button>
        </div>
      `;
    } else if (isCompleted) {
      actionButtons = `
        <button class="btn btn-sm btn-outline-custom" onclick="updateModuleStatus(${mod.id}, 'In Progress')">
          <i class="bi bi-arrow-counterclockwise me-1"></i> Reopen Module
        </button>
      `;
    }

    return `
      <div class="roadmap-step ${stepClass}">
        <div class="roadmap-dot">${dotContent}</div>
        <div class="roadmap-card p-4">
          <div class="roadmap-header mb-2">
            <div>
              <div class="d-flex align-items-center gap-2 flex-wrap mb-1">
                <span class="skill-priority-badge ${priorityBadgeClass}">${mod.priority} Priority</span>
                <span class="badge bg-light text-muted border small"><i class="bi bi-clock me-1"></i>~${mod.estimated_duration_hours} Hours</span>
                ${mod.prerequisites ? `<span class="badge bg-light text-muted border small">Prereq: ${mod.prerequisites}</span>` : ''}
              </div>
              <h5 class="roadmap-title text-dark mb-0">${mod.topic_name}</h5>
            </div>
            <span class="roadmap-status-badge ${badgeClass}">${mod.status}</span>
          </div>

          <p class="text-muted small mb-3">${mod.description || ''}</p>

          ${objectivesHtml}
          ${exerciseHtml}
          ${resourcesHtml}

          <div class="pt-3 border-top d-flex justify-content-between align-items-center">
            <span class="text-muted small">
              ${isCompleted && mod.completed_at ? `<i class="bi bi-check-circle text-success me-1"></i>Completed` : `Status: <strong>${mod.status}</strong>`}
            </span>
            <div>
              ${actionButtons}
            </div>
          </div>
        </div>
      </div>
    `;
  }).join('');
}

/**
 * Updates a module's learning status and dynamically recalculates roadmap totals
 */
async function updateModuleStatus(moduleId, newStatus) {
  if (!moduleId || !newStatus) return;

  try {
    const res = await fetch(`/api/roadmap/items/${moduleId}/status`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      body: JSON.stringify({ status: newStatus })
    });

    if (res.ok) {
      const data = await res.json();
      if (data.success && data.roadmap) {
        currentRoadmapData = data.roadmap;
        renderRoadmap(currentRoadmapData);
        showToast(data.message || `Module status updated to ${newStatus}.`);
        return;
      }
    } else {
      const errData = await res.json();
      alert(errData.error || 'Failed to update module progress.');
    }
  } catch (err) {
    console.error('[InternAI] Error updating module status:', err);
  }
}

/**
 * Generates a new roadmap from the server
 */
async function generateRoadmap(internshipId) {
  const loadingEl = document.getElementById('loadingState');
  const emptyState = document.getElementById('emptyRoadmapState');
  const content = document.getElementById('roadmapContent');

  if (loadingEl) loadingEl.classList.remove('d-none');
  if (emptyState) emptyState.classList.add('d-none');
  if (content) content.classList.add('opacity-50');

  try {
    const payload = internshipId ? { internship_id: parseInt(internshipId, 10) } : {};
    const res = await fetch('/api/roadmap/generate', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      body: JSON.stringify(payload)
    });

    if (res.ok) {
      const data = await res.json();
      if (data.success && data.roadmap) {
        showToast(data.message || 'Roadmap generated successfully!');
        // Reload all roadmaps to populate selector
        await loadRoadmaps();
        // Select the newly generated roadmap
        if (data.roadmap.id) {
          const selector = document.getElementById('roadmapSelector');
          if (selector) selector.value = data.roadmap.id;
          currentRoadmapId = data.roadmap.id;
          fetchRoadmapDetails(currentRoadmapId);
        }
      }
    } else {
      const errData = await res.json();
      alert(errData.error || 'Failed to generate roadmap.');
    }
  } catch (err) {
    console.error('[InternAI] Error generating roadmap:', err);
  } finally {
    if (loadingEl) loadingEl.classList.add('d-none');
    if (content) content.classList.remove('opacity-50');
  }
}

/**
 * Deletes the active roadmap
 */
async function deleteActiveRoadmap() {
  if (!currentRoadmapId) {
    alert('No active roadmap selected to delete.');
    return;
  }

  if (!confirm('Are you sure you want to delete this learning roadmap? All module progress will be removed.')) {
    return;
  }

  try {
    const res = await fetch(`/api/roadmap/${currentRoadmapId}`, {
      method: 'DELETE'
    });

    if (res.ok) {
      showToast('Roadmap deleted successfully.');
      currentRoadmapId = null;
      currentRoadmapData = null;
      loadRoadmaps();
    } else {
      const errData = await res.json();
      alert(errData.error || 'Failed to delete roadmap.');
    }
  } catch (err) {
    console.error('[InternAI] Error deleting roadmap:', err);
  }
}

/**
 * Toast feedback helper
 */
function showToast(message) {
  let toastEl = document.getElementById('internaiToast');
  if (!toastEl) {
    const toastContainer = document.createElement('div');
    toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    toastContainer.style.zIndex = '1090';
    toastContainer.innerHTML = `
      <div id="internaiToast" class="toast align-items-center text-white bg-primary border-0 shadow" role="alert" aria-live="assertive" aria-atomic="true">
        <div class="d-flex">
          <div class="toast-body d-flex align-items-center gap-2">
            <i class="bi bi-info-circle-fill"></i>
            <span id="toastMsg">Notification</span>
          </div>
          <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
        </div>
      </div>
    `;
    document.body.appendChild(toastContainer);
    toastEl = document.getElementById('internaiToast');
  }

  const msgSpan = document.getElementById('toastMsg');
  if (msgSpan) msgSpan.textContent = message;

  if (window.bootstrap && window.bootstrap.Toast) {
    const bsToast = new bootstrap.Toast(toastEl, { delay: 3500 });
    bsToast.show();
  }
}

/**
 * Event bindings
 */
function bindEvents() {
  const selector = document.getElementById('roadmapSelector');
  if (selector) {
    selector.addEventListener('change', (e) => {
      currentRoadmapId = e.target.value;
      fetchRoadmapDetails(currentRoadmapId);
    });
  }

  const refreshBtn = document.getElementById('refreshRoadmapBtn');
  if (refreshBtn) {
    refreshBtn.addEventListener('click', () => {
      if (currentRoadmapId) {
        fetchRoadmapDetails(currentRoadmapId);
      } else {
        loadRoadmaps();
      }
    });
  }

  const deleteBtn = document.getElementById('deleteRoadmapBtn');
  if (deleteBtn) {
    deleteBtn.addEventListener('click', deleteActiveRoadmap);
  }

  // Confirm generate modal button
  const confirmBtn = document.getElementById('confirmGenerateBtn');
  if (confirmBtn) {
    confirmBtn.addEventListener('click', () => {
      const selectEl = document.getElementById('modalInternshipSelect');
      const selectedId = selectEl ? selectEl.value : null;

      // Close modal
      const modalEl = document.getElementById('generateRoadmapModal');
      if (modalEl && window.bootstrap && window.bootstrap.Modal) {
        const modalInstance = bootstrap.Modal.getInstance(modalEl);
        if (modalInstance) modalInstance.hide();
      }

      generateRoadmap(selectedId);
    });
  }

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
