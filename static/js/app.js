/**
 * AI Face Recognition Attendance System
 * Main Application Logic — SPA Router + Pages
 */

/* ════════════════════════════════════════════════
   UTILITIES
   ════════════════════════════════════════════════ */

// Toast notifications
const Toast = {
  show(message, type = 'info', duration = 4000) {
    const icons = { success: 'fa-check-circle', error: 'fa-times-circle', info: 'fa-info-circle', warning: 'fa-exclamation-triangle' };
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
      <i class="fas ${icons[type] || icons.info} toast-icon"></i>
      <span class="toast-msg">${message}</span>
      <i class="fas fa-times toast-close" onclick="this.parentElement.remove()"></i>`;
    container.appendChild(toast);
    setTimeout(() => {
      toast.classList.add('hiding');
      setTimeout(() => toast.remove(), 300);
    }, duration);
  }
};

// Format datetime
function fmtDateTime(dt) {
  if (!dt) return '—';
  return new Date(dt).toLocaleString('en-US', { month: 'short', day: '2-digit', hour: '2-digit', minute: '2-digit' });
}
function fmtTime(dt) {
  if (!dt) return '—';
  return new Date(dt).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: true });
}
function fmtDate(dt) {
  if (!dt) return '—';
  return new Date(dt).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: '2-digit' });
}
function todayStr() {
  return new Date().toISOString().split('T')[0];
}
function initials(name = '') {
  return name.split(' ').slice(0, 2).map(w => w[0]).join('').toUpperCase();
}
function statusBadge(status) {
  const map = { Present: 'badge-present', Late: 'badge-late', Absent: 'badge-absent' };
  return `<span class="badge ${map[status] || 'badge-absent'}">${status || 'Absent'}</span>`;
}

// Button loading state
function setLoading(btn, loading) {
  if (!btn) return;
  if (loading) {
    btn.classList.add('loading');
    btn.disabled = true;
  } else {
    btn.classList.remove('loading');
    btn.disabled = false;
  }
}

/* ════════════════════════════════════════════════
   ROUTER
   ════════════════════════════════════════════════ */
const Router = {
  pages: ['dashboard', 'employees', 'scan', 'reports', 'login'],
  current: null,

  navigate(page) {
    if (!Auth.isLoggedIn() && page !== 'login') page = 'login';
    if (Auth.isLoggedIn() && page === 'login')  page = 'dashboard';

    this.current = page;

    // Show/hide shell vs login
    const shell = document.getElementById('app-shell');
    const loginPage = document.getElementById('login-page');
    if (page === 'login') {
      loginPage.style.display = 'flex';
      shell.classList.remove('visible');
    } else {
      loginPage.style.display = 'none';
      shell.classList.add('visible');
    }

    // Activate page content
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    const el = document.getElementById(`page-${page}`);
    if (el) el.classList.add('active');

    // Nav highlight
    document.querySelectorAll('.nav-item').forEach(n => {
      n.classList.toggle('active', n.dataset.page === page);
    });

    // Update page title
    const titles = {
      dashboard: ['Dashboard', 'Overview & today\'s attendance'],
      employees: ['Employees', 'Manage employee records & face data'],
      scan:      ['Live Face Scan', 'Mark attendance via facial recognition'],
      reports:   ['Attendance Reports', 'View and export attendance data'],
    };
    const [title, subtitle] = titles[page] || ['', ''];
    document.getElementById('page-heading').textContent  = title;
    document.getElementById('page-subheading').textContent = subtitle;

    // Load page data
    if (page === 'dashboard')  Pages.dashboard.load();
    if (page === 'employees')  Pages.employees.load();
    if (page === 'scan')       Pages.scan.init();
    if (page === 'reports')    Pages.reports.load();

    history.replaceState(null, '', `#${page}`);
  }
};
window.Router = Router;

/* ════════════════════════════════════════════════
   LOGIN PAGE
   ════════════════════════════════════════════════ */
async function handleLogin(e) {
  e.preventDefault();
  const btn   = document.getElementById('login-btn');
  const user  = document.getElementById('login-username').value.trim();
  const pass  = document.getElementById('login-password').value;
  const errEl = document.getElementById('login-error');

  errEl.textContent = '';
  setLoading(btn, true);

  try {
    const data = await API.login(user, pass);
    Auth.setToken(data.access_token);

    // Get profile
    const me = await API.me();
    Auth.setUser(me);

    // Update UI with user info
    document.getElementById('sidebar-username').textContent = me.username;
    document.getElementById('sidebar-user-initial').textContent = initials(me.username);
    document.getElementById('header-username').textContent = me.username;

    Router.navigate('dashboard');
    Toast.show(`Welcome back, ${me.username}!`, 'success');
  } catch (err) {
    errEl.textContent = err.message;
    Toast.show(err.message, 'error');
  } finally {
    setLoading(btn, false);
  }
}

/* ════════════════════════════════════════════════
   PAGES
   ════════════════════════════════════════════════ */
const Pages = {

  /* ── Dashboard ──────────────────────────── */
  dashboard: {
    chart: null,

    async load() {
      try {
        const [todayData, empData] = await Promise.all([
          API.attendance.today(),
          API.employees.list({ limit: 200 }),
        ]);

        const { summary, records } = todayData;

        // Stats
        document.getElementById('stat-present').textContent = summary.present;
        document.getElementById('stat-late').textContent = summary.late;
        document.getElementById('stat-absent').textContent = summary.absent;
        document.getElementById('stat-rate').textContent = summary.attendance_rate + '%';
        document.getElementById('stat-employees').textContent = empData.total;

        // Today table
        const tbody = document.getElementById('today-tbody');
        if (!records.length) {
          tbody.innerHTML = `<tr><td colspan="6"><div class="empty-state"><i class="fas fa-calendar-times"></i><h3>No attendance yet</h3><p>Attendance records will appear here once employees scan in</p></div></td></tr>`;
          return;
        }
        tbody.innerHTML = records.map(r => `
          <tr>
            <td>
              <div class="emp-cell">
                <div class="emp-avatar">${initials(r.employee_name)}</div>
                <div>
                  <div class="emp-name">${r.employee_name}</div>
                  <div class="emp-code">${r.employee_code}</div>
                </div>
              </div>
            </td>
            <td><span class="text-sm text-secondary">${r.department || '—'}</span></td>
            <td><span class="text-sm">${fmtTime(r.check_in)}</span></td>
            <td><span class="text-sm">${r.check_out ? fmtTime(r.check_out) : '<span class="badge badge-pending">Active</span>'}</span></td>
            <td>${statusBadge(r.status)}</td>
            <td>
              <div class="flex gap-2">
                ${!r.check_out ? `<button class="btn btn-ghost btn-sm" onclick="Pages.dashboard.checkout(${r.employee_id})"><i class="fas fa-sign-out-alt"></i> Out</button>` : ''}
              </div>
            </td>
          </tr>
        `).join('');

        // Mini chart
        this.renderDonut(summary);
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    },

    renderDonut(summary) {
      const ctx = document.getElementById('donut-chart');
      if (!ctx) return;
      if (this.chart) this.chart.destroy();
      this.chart = new Chart(ctx, {
        type: 'doughnut',
        data: {
          labels: ['Present', 'Late', 'Absent'],
          datasets: [{
            data: [summary.present, summary.late, summary.absent],
            backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
            borderColor: '#111827',
            borderWidth: 3,
          }]
        },
        options: {
          cutout: '72%',
          plugins: {
            legend: { display: false },
            tooltip: { callbacks: { label: (c) => ` ${c.label}: ${c.raw}` } }
          },
          animation: { animateRotate: true, duration: 800 }
        }
      });
    },

    async checkout(empId) {
      try {
        await API.attendance.checkout(empId);
        Toast.show('Check-out recorded successfully', 'success');
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    }
  },

  /* ── Employees ──────────────────────────── */
  employees: {
    list: [],

    async load(search = '') {
      const tbody = document.getElementById('employees-tbody');
      tbody.innerHTML = `<tr><td colspan="7"><div class="table-loader"><div class="spinner"></div> Loading employees...</div></td></tr>`;
      try {
        const params = { limit: 100 };
        if (search) params.search = search;
        const data = await API.employees.list(params);
        this.list = data.employees;
        document.getElementById('emp-count').textContent = `${data.total} employees`;
        this.render(data.employees);
      } catch (err) {
        Toast.show(err.message, 'error');
        tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><i class="fas fa-exclamation-triangle"></i><p>${err.message}</p></div></td></tr>`;
      }
    },

    render(employees) {
      const tbody = document.getElementById('employees-tbody');
      if (!employees.length) {
        tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><i class="fas fa-users"></i><h3>No employees found</h3><p>Register your first employee to get started</p></div></td></tr>`;
        return;
      }
      tbody.innerHTML = employees.map(e => `
        <tr onclick="Pages.employees.openDetails(event, ${e.id})" style="cursor: pointer;">
          <td>
            <div class="emp-cell">
              <div class="emp-avatar">${initials(e.name)}</div>
              <div>
                <div class="emp-name">${e.name}</div>
                <div class="emp-code">${e.employee_code}</div>
              </div>
            </div>
          </td>
          <td><span class="text-sm">${e.email}</span></td>
          <td><span class="text-sm text-secondary">${e.department || '—'}</span></td>
          <td><span class="text-sm text-secondary">${e.position || '—'}</span></td>
          <td>${e.face_registered
            ? '<span class="badge badge-registered"><i class="fas fa-check"></i> Registered</span>'
            : '<span class="badge badge-pending"><i class="fas fa-clock"></i> Pending</span>'
          }</td>
          <td>${e.is_active
            ? '<span class="badge badge-active">Active</span>'
            : '<span class="badge badge-inactive">Inactive</span>'
          }</td>
          <td>
            <div class="flex gap-2">
              <button class="btn btn-ghost btn-sm" onclick="Pages.employees.openUpdateFace(${e.id}, '${e.name}')" title="Update Face">
                <i class="fas fa-camera"></i>
              </button>
              <button class="btn btn-ghost btn-sm" onclick="Pages.employees.deactivate(${e.id}, '${e.name}')" title="Deactivate">
                <i class="fas fa-user-slash"></i>
              </button>
            </div>
          </td>
        </tr>
      `).join('');
    },

    openDetails(event, id) {
      if (event.target.closest('button') || event.target.closest('.flex.gap-2')) return;
      this.showDetailsModal(id);
    },

    async showDetailsModal(id) {
      try {
        const emp = await API.employees.get(id);
        
        document.getElementById('det-emp-avatar').textContent = initials(emp.name);
        document.getElementById('det-emp-name').textContent = emp.name;
        document.getElementById('det-emp-code').textContent = emp.employee_code;
        document.getElementById('det-emp-email').textContent = emp.email;
        document.getElementById('det-emp-phone').textContent = emp.phone || '—';
        document.getElementById('det-emp-dept').textContent = emp.department || '—';
        document.getElementById('det-emp-position').textContent = emp.position || '—';
        
        const faceBadge = emp.face_registered
          ? '<span class="badge badge-registered"><i class="fas fa-check"></i> Registered</span>'
          : '<span class="badge badge-pending"><i class="fas fa-clock"></i> Pending</span>';
        document.getElementById('det-emp-face').innerHTML = faceBadge;
        
        const statusBadge = emp.is_active
          ? '<span class="badge badge-active">Active</span>'
          : '<span class="badge badge-inactive">Inactive</span>';
        document.getElementById('det-emp-status').innerHTML = statusBadge;
        
        document.getElementById('btn-det-update-face').onclick = () => {
          document.getElementById('employee-detail-modal').classList.remove('open');
          this.openUpdateFace(emp.id, emp.name);
        };

        document.getElementById('btn-det-edit-emp').onclick = () => {
          this.openEditEmployee(emp);
        };
        
        document.getElementById('btn-det-remove-emp').onclick = () => {
          this.hardDelete(emp.id, emp.name);
        };

        document.getElementById('det-log-emp-id').value = emp.id;
        document.getElementById('det-log-date').value = todayStr();
        document.getElementById('det-log-in').value = '';
        document.getElementById('det-log-out').value = '';
        document.getElementById('det-log-status').value = 'Auto';
        document.getElementById('det-log-notes').value = '';

        const now = new Date();
        document.getElementById('det-year').value = now.getFullYear();
        document.getElementById('det-month').value = now.getMonth() + 1;

        await this.loadAnalytics(emp.id);

        document.getElementById('employee-detail-modal').classList.add('open');
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    },

    async loadAnalytics(empId) {
      const year = parseInt(document.getElementById('det-year').value);
      const month = parseInt(document.getElementById('det-month').value);
      const tbody = document.getElementById('det-tbody');
      
      tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 20px;"><div class="spinner" style="margin: 0 auto;"></div></td></tr>`;
      
      try {
        const data = await API.attendance.employeeAnalytics(empId, year, month);
        
        const stats = data.yearly_stats;
        document.getElementById('det-yearly-pct').textContent = stats.attendance_percentage.toFixed(1) + '%';
        document.getElementById('det-stat-expected').textContent = stats.total_expected_days;
        document.getElementById('det-stat-present').textContent = stats.present_days;
        document.getElementById('det-stat-late').textContent = stats.late_days;
        document.getElementById('det-stat-absent').textContent = stats.absent_days;
        
        const monthsNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        const monthsContainer = document.getElementById('det-months-container');
        
        monthsContainer.innerHTML = data.monthly_breakdown.map(item => {
          const pct = item.attendance_percentage;
          const color = pct >= 80 ? '#10b981' : pct >= 60 ? '#f59e0b' : '#ef4444';
          const name = monthsNames[item.month - 1];
          return `
            <div style="background: rgba(255,255,255,0.01); padding: 8px; border-radius: 6px; border: 1px solid rgba(255,255,255,0.02); display: flex; flex-direction: column; align-items: center; justify-content: center;">
              <span class="text-xs font-semibold text-muted">${name}</span>
              <span style="font-size: 13px; font-weight: 700; color: ${color}; margin-top: 2px;">${pct.toFixed(0)}%</span>
            </div>
          `;
        }).join('');
        
        const records = data.monthly_records;
        if (!records.length) {
          tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 20px;" class="text-muted">No attendance logs for this month</td></tr>`;
          return;
        }
        
        tbody.innerHTML = records.map(r => {
          let checkInTime = '—';
          if (r.check_in) {
            checkInTime = new Date(r.check_in).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: false });
          }
          let checkOutTime = '—';
          if (r.check_out) {
            checkOutTime = new Date(r.check_out).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: false });
          }
          
          return `
            <tr>
              <td style="padding: 8px 12px; font-weight: 500;">${fmtDate(r.attendance_date)}</td>
              <td style="padding: 8px 12px;">${checkInTime}</td>
              <td style="padding: 8px 12px;">${checkOutTime}</td>
              <td style="padding: 8px 12px;">${statusBadge(r.status)}</td>
              <td style="padding: 8px 12px;" class="text-secondary">${r.notes || '—'}</td>
            </tr>
          `;
        }).join('');
      } catch (err) {
        tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 20px;" class="text-danger">${err.message}</td></tr>`;
      }
    },

    async hardDelete(id, name) {
      if (!confirm(`WARNING: Are you absolutely sure you want to permanently delete employee "${name}"?\nAll of their attendance history and face encoding data will be destroyed forever.`)) return;
      try {
        await API.employees.hardDelete(id);
        Toast.show(`${name} has been permanently removed`, 'success');
        document.getElementById('employee-detail-modal').classList.remove('open');
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    },

    async submitManualLog(e) {
      e.preventDefault();
      const empId = document.getElementById('det-log-emp-id').value;
      const dateVal = document.getElementById('det-log-date').value;
      const checkInTime = document.getElementById('det-log-in').value;
      const checkOutTime = document.getElementById('det-log-out').value;
      let statusVal = document.getElementById('det-log-status').value;
      const notes = document.getElementById('det-log-notes').value.trim();
      const btn = document.getElementById('det-log-btn');
      
      setLoading(btn, true);
      try {
        let check_in = null;
        let check_out = null;
        
        if (checkInTime) {
          check_in = dateVal + 'T' + checkInTime;
        }
        if (checkOutTime) {
          check_out = dateVal + 'T' + checkOutTime;
        }
        
        const payload = {
          employee_id: parseInt(empId),
          attendance_date: dateVal,
          check_in,
          check_out,
          status: statusVal === 'Auto' ? null : statusVal,
          notes: notes || null
        };
        
        const result = await API.attendance.saveManual(payload);
        Toast.show(result.message, 'success');
        
        await this.loadAnalytics(empId);
        
        document.getElementById('det-log-in').value = '';
        document.getElementById('det-log-out').value = '';
        document.getElementById('det-log-status').value = 'Auto';
        document.getElementById('det-log-notes').value = '';
      } catch (err) {
        Toast.show(err.message, 'error');
      } finally {
        setLoading(btn, false);
      }
    },

    async deactivate(id, name) {
      if (!confirm(`Deactivate "${name}"? Their attendance history will be preserved.`)) return;
      try {
        await API.employees.deactivate(id);
        Toast.show(`${name} has been deactivated`, 'success');
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    },

    openEditEmployee(emp) {
      document.getElementById('edit-emp-id').value = emp.id;
      document.getElementById('edit-emp-code').value = emp.employee_code;
      document.getElementById('edit-emp-name').value = emp.name;
      document.getElementById('edit-emp-email').value = emp.email;
      document.getElementById('edit-emp-phone').value = emp.phone || '';
      document.getElementById('edit-emp-dept').value = emp.department || '';
      document.getElementById('edit-emp-position').value = emp.position || '';
      
      document.getElementById('edit-emp-modal').classList.add('open');
    },

    async submitEditEmployee(e) {
      e.preventDefault();
      const id = document.getElementById('edit-emp-id').value;
      const btn = document.getElementById('edit-emp-btn');
      
      setLoading(btn, true);
      try {
        const payload = {
          name: document.getElementById('edit-emp-name').value.trim(),
          email: document.getElementById('edit-emp-email').value.trim(),
          phone: document.getElementById('edit-emp-phone').value.trim() || null,
          department: document.getElementById('edit-emp-dept').value.trim() || null,
          position: document.getElementById('edit-emp-position').value.trim() || null
        };
        
        await API.employees.update(id, payload);
        Toast.show('Employee details updated successfully!', 'success');
        
        document.getElementById('edit-emp-modal').classList.remove('open');
        
        const updatedEmp = await API.employees.get(id);
        document.getElementById('det-emp-avatar').textContent = initials(updatedEmp.name);
        document.getElementById('det-emp-name').textContent = updatedEmp.name;
        document.getElementById('det-emp-email').textContent = updatedEmp.email;
        document.getElementById('det-emp-phone').textContent = updatedEmp.phone || '—';
        document.getElementById('det-emp-dept').textContent = updatedEmp.department || '—';
        document.getElementById('det-emp-position').textContent = updatedEmp.position || '—';
        
        document.getElementById('btn-det-update-face').onclick = () => {
          document.getElementById('employee-detail-modal').classList.remove('open');
          this.openUpdateFace(updatedEmp.id, updatedEmp.name);
        };
        document.getElementById('btn-det-edit-emp').onclick = () => {
          this.openEditEmployee(updatedEmp);
        };

        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      } finally {
        setLoading(btn, false);
      }
    },

    openAdd() {
      document.getElementById('add-emp-form').reset();
      document.getElementById('emp-img-preview').style.display = 'none';
      document.getElementById('emp-upload-placeholder').style.display = 'block';
      document.getElementById('add-emp-modal').classList.add('open');
    },

    openUpdateFace(id, name) {
      document.getElementById('update-face-emp-id').value = id;
      document.getElementById('update-face-emp-name').textContent = name;
      document.getElementById('update-face-modal').classList.add('open');
    },

    async submitAdd(e) {
      e.preventDefault();
      const btn = document.getElementById('add-emp-btn');
      setLoading(btn, true);
      try {
        const form = new FormData(document.getElementById('add-emp-form'));
        await API.employees.create(form);
        Toast.show('Employee registered successfully!', 'success');
        document.getElementById('add-emp-modal').classList.remove('open');
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      } finally {
        setLoading(btn, false);
      }
    },

    async submitUpdateFace(e) {
      e.preventDefault();
      const btn = document.getElementById('update-face-btn');
      const id  = document.getElementById('update-face-emp-id').value;
      setLoading(btn, true);
      try {
        const form = new FormData(document.getElementById('update-face-form'));
        await API.employees.updateFace(id, form);
        Toast.show('Face image updated successfully!', 'success');
        document.getElementById('update-face-modal').classList.remove('open');
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      } finally {
        setLoading(btn, false);
      }
    },

    previewImage(input, previewId, placeholderId) {
      const file = input.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = (e) => {
        const img = document.getElementById(previewId);
        img.src = e.target.result;
        img.style.display = 'block';
        document.getElementById(placeholderId).style.display = 'none';
      };
      reader.readAsDataURL(file);
    }
  },

  /* ── Live Scan ──────────────────────────── */
  scan: {
    stream: null,
    scanning: false,
    autoMode: false,
    autoInterval: null,
    recentScans: [],

    init() {
      this.updateIndicator('ready', 'Camera Ready');
      // Don't auto-start camera to avoid permission issues on init
    },

    async startCamera() {
      try {
        const video = document.getElementById('camera-video');
        const placeholder = document.getElementById('camera-placeholder');

        this.stream = await navigator.mediaDevices.getUserMedia({
          video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' }
        });
        video.srcObject = this.stream;
        video.style.display = 'block';
        placeholder.style.display = 'none';

        document.getElementById('btn-start-cam').style.display = 'none';
        document.getElementById('btn-stop-cam').style.display  = 'inline-flex';
        document.getElementById('btn-capture').disabled = false;
        document.getElementById('btn-auto-scan').disabled = false;

        this.updateIndicator('active', 'Camera Live');
        Toast.show('Camera started', 'info');
      } catch (err) {
        Toast.show('Camera access denied: ' + err.message, 'error');
        this.updateIndicator('error', 'Camera Error');
      }
    },

    stopCamera() {
      if (this.stream) {
        this.stream.getTracks().forEach(t => t.stop());
        this.stream = null;
      }
      this.stopAutoScan();

      const video = document.getElementById('camera-video');
      video.srcObject = null;
      video.style.display = 'none';
      document.getElementById('camera-placeholder').style.display = 'flex';
      document.getElementById('btn-start-cam').style.display  = 'inline-flex';
      document.getElementById('btn-stop-cam').style.display   = 'none';
      document.getElementById('btn-capture').disabled = true;
      document.getElementById('btn-auto-scan').disabled = true;

      this.updateIndicator('ready', 'Camera Off');
    },

    captureFrame() {
      const video = document.getElementById('camera-video');
      if (!video.srcObject) return null;
      const canvas = document.createElement('canvas');
      canvas.width  = video.videoWidth  || 640;
      canvas.height = video.videoHeight || 480;
      canvas.getContext('2d').drawImage(video, 0, 0);
      return canvas.toDataURL('image/jpeg', 0.85);
    },

    async markAttendance() {
      if (this.scanning) return;
      const base64 = this.captureFrame();
      if (!base64) { Toast.show('No camera feed', 'warning'); return; }

      this.scanning = true;
      this.updateIndicator('active', 'Recognizing...');
      document.getElementById('btn-capture').disabled = true;

      // Show scanning animation
      document.getElementById('result-placeholder').style.display = 'none';
      document.getElementById('recognition-result').classList.add('visible');
      document.querySelector('.result-success').classList.remove('show');
      document.querySelector('.result-failure').classList.remove('show');

      try {
        const result = await API.attendance.mark(base64);

        if (result.success) {
          this.showSuccess(result);
          this.updateIndicator('success', result.action === 'check_in' ? 'Checked In' : 'Checked Out');
          this.addRecentScan(result);
        } else {
          this.showFailure(result);
          this.updateIndicator('error', 'Not Recognized');
        }
      } catch (err) {
        this.showFailure({ message: err.message });
        this.updateIndicator('error', 'Error');
        Toast.show(err.message, 'error');
      } finally {
        this.scanning = false;
        setTimeout(() => {
          document.getElementById('btn-capture').disabled = false;
          this.updateIndicator('active', 'Camera Live');
        }, 2000);
      }
    },

    showSuccess(result) {
      const el = document.querySelector('.result-success');
      const actionText = result.action === 'check_in' ? 'Checked In' : 'Checked Out';
      const actionIcon = result.action === 'check_in' ? 'fa-sign-in-alt' : 'fa-sign-out-alt';

      el.innerHTML = `
        <div class="result-icon-wrap"><i class="fas fa-check-circle"></i></div>
        <div class="result-name">${result.employee_name || 'Employee'}</div>
        <div class="result-sub">${result.message || actionText}</div>
        <div class="result-meta">
          <span class="result-tag"><i class="fas fa-id-badge"></i> ${result.employee_code || ''}</span>
          <span class="result-tag"><i class="fas ${actionIcon}"></i> ${actionText}</span>
          <span class="result-tag"><i class="fas fa-clock"></i> ${new Date().toLocaleTimeString()}</span>
          ${result.status ? `<span class="result-tag"><i class="fas fa-circle"></i> ${result.status}</span>` : ''}
        </div>
        ${result.confidence_score != null ? `
          <div style="width:100%;margin-top:16px;">
            <div class="confidence-label"><span>Confidence</span><span>${(result.confidence_score * 100).toFixed(1)}%</span></div>
            <div class="confidence-bar"><div class="confidence-fill" style="width:${result.confidence_score * 100}%"></div></div>
          </div>` : ''}
      `;
      el.classList.add('show');
      Toast.show(result.message, 'success', 5000);
    },

    showFailure(result) {
      const el = document.querySelector('.result-failure');
      el.innerHTML = `
        <div class="result-icon-wrap"><i class="fas fa-times-circle"></i></div>
        <div class="result-name">Not Recognized</div>
        <div class="result-sub">${result.message || 'Face could not be matched'}</div>
        ${result.confidence_score != null ? `
          <div style="width:100%;margin-top:16px;">
            <div class="confidence-label"><span>Confidence</span><span>${(result.confidence_score * 100).toFixed(1)}%</span></div>
            <div class="confidence-bar"><div class="confidence-fill" style="width:${result.confidence_score * 100}%;background:linear-gradient(90deg,#ef4444,#f87171)"></div></div>
          </div>` : ''}
      `;
      el.classList.add('show');
    },

    toggleAutoScan() {
      const btn = document.getElementById('btn-auto-scan');
      if (this.autoMode) {
        this.stopAutoScan();
        btn.innerHTML = '<i class="fas fa-robot"></i> Auto Scan';
        btn.className = btn.className.replace('btn-danger', 'btn-outline');
        Toast.show('Auto scan stopped', 'info');
      } else {
        this.autoMode = true;
        this.autoInterval = setInterval(() => this.markAttendance(), 5000);
        btn.innerHTML = '<i class="fas fa-stop"></i> Stop Auto';
        btn.className = btn.className.replace('btn-outline', 'btn-danger');
        Toast.show('Auto scan enabled (every 5 seconds)', 'info');
      }
    },

    stopAutoScan() {
      this.autoMode = false;
      clearInterval(this.autoInterval);
    },

    updateIndicator(type, text) {
      const dot = document.getElementById('scan-dot');
      const txt = document.getElementById('scan-text');
      dot.className = 'scan-dot';
      if (type === 'active')  dot.classList.add('active');
      if (type === 'success') dot.classList.add('success');
      if (type === 'error')   dot.classList.add('error');
      txt.textContent = text;
    },

    addRecentScan(result) {
      this.recentScans.unshift({ ...result, time: new Date() });
      if (this.recentScans.length > 8) this.recentScans.pop();
      this.renderRecentScans();
    },

    renderRecentScans() {
      const el = document.getElementById('recent-scans-list');
      if (!this.recentScans.length) {
        el.innerHTML = '<p class="text-sm text-muted" style="text-align:center;padding:20px;">No scans yet</p>';
        return;
      }
      el.innerHTML = this.recentScans.map(s => `
        <div class="recent-scan-item">
          <div class="scan-emp-avatar">${initials(s.employee_name || '?')}</div>
          <div class="scan-emp-info">
            <div class="scan-emp-name">${s.employee_name || 'Unknown'}</div>
            <div class="scan-emp-time">${s.action === 'check_in' ? 'Check In' : 'Check Out'} • ${s.time.toLocaleTimeString()}</div>
          </div>
          ${statusBadge(s.status)}
        </div>
      `).join('');
    }
  },

  /* ── Reports ────────────────────────────── */
  reports: {
    async load() {
      const today = todayStr();
      document.getElementById('report-start').value = today;
      document.getElementById('report-end').value   = today;
    },

    async fetchReport() {
      const start  = document.getElementById('report-start').value;
      const end    = document.getElementById('report-end').value;
      const dept   = document.getElementById('report-dept').value;
      const btn    = document.getElementById('btn-fetch-report');

      if (!start || !end) { Toast.show('Select date range', 'warning'); return; }

      setLoading(btn, true);
      const tbody = document.getElementById('report-tbody');
      tbody.innerHTML = `<tr><td colspan="7"><div class="table-loader"><div class="spinner"></div> Fetching report...</div></td></tr>`;

      try {
        const params = { start_date: start, end_date: end };
        if (dept) params.department = dept;
        const data = await API.attendance.report(params);

        const { summary, records } = data;
        document.getElementById('rep-total').textContent  = summary.total_employees;
        document.getElementById('rep-present').textContent = summary.present;
        document.getElementById('rep-late').textContent   = summary.late;
        document.getElementById('rep-absent').textContent = summary.absent;
        document.getElementById('rep-rate').textContent   = summary.attendance_rate + '%';

        if (!records.length) {
          tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><i class="fas fa-calendar-times"></i><h3>No records found</h3><p>No attendance data for this range</p></div></td></tr>`;
          return;
        }

        tbody.innerHTML = records.map(r => `
          <tr>
            <td>${fmtDate(r.attendance_date)}</td>
            <td>
              <div class="emp-cell">
                <div class="emp-avatar" style="width:28px;height:28px;font-size:10px">${initials(r.employee_name)}</div>
                <div>
                  <div class="emp-name">${r.employee_name}</div>
                  <div class="emp-code">${r.employee_code}</div>
                </div>
              </div>
            </td>
            <td><span class="text-sm text-secondary">${r.department || '—'}</span></td>
            <td><span class="text-sm">${fmtTime(r.check_in)}</span></td>
            <td><span class="text-sm">${r.check_out ? fmtTime(r.check_out) : '<span class="badge badge-pending">Active</span>'}</span></td>
            <td>${statusBadge(r.status)}</td>
            <td><span class="text-xs text-muted">${r.confidence_score != null ? (r.confidence_score * 100).toFixed(0) + '%' : '—'}</span></td>
          </tr>
        `).join('');
      } catch (err) {
        Toast.show(err.message, 'error');
        tbody.innerHTML = '';
      } finally {
        setLoading(btn, false);
      }
    },

    async exportCSV() {
      const start = document.getElementById('report-start').value;
      const end   = document.getElementById('report-end').value;
      if (!start || !end) { Toast.show('Select date range first', 'warning'); return; }
      try {
        const res = await API.attendance.exportCSV({ start_date: start, end_date: end });
        await downloadFile(res, `attendance_${start}_${end}.csv`);
        Toast.show('CSV downloaded!', 'success');
      } catch (err) { Toast.show(err.message, 'error'); }
    },

    async exportExcel() {
      const start = document.getElementById('report-start').value;
      const end   = document.getElementById('report-end').value;
      if (!start || !end) { Toast.show('Select date range first', 'warning'); return; }
      try {
        const res = await API.attendance.exportExcel({ start_date: start, end_date: end });
        await downloadFile(res, `attendance_${start}_${end}.xlsx`);
        Toast.show('Excel downloaded!', 'success');
      } catch (err) { Toast.show(err.message, 'error'); }
    }
  }
};

/* ════════════════════════════════════════════════
   BOOTSTRAP
   ════════════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', () => {
  // Login form
  document.getElementById('login-form').addEventListener('submit', handleLogin);

  // Nav items
  document.querySelectorAll('.nav-item[data-page]').forEach(item => {
    item.addEventListener('click', () => Router.navigate(item.dataset.page));
  });

  // Logout
  document.getElementById('btn-logout').addEventListener('click', () => {
    Auth.logout();
    Pages.scan.stopCamera();
    Router.navigate('login');
    Toast.show('Logged out successfully', 'info');
  });

  // Employee search
  let searchTimer;
  document.getElementById('emp-search').addEventListener('input', (e) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => Pages.employees.load(e.target.value), 400);
  });

  // Employee image preview
  document.getElementById('emp-face-input').addEventListener('change', function() {
    Pages.employees.previewImage(this, 'emp-img-preview', 'emp-upload-placeholder');
  });
  document.getElementById('update-face-input').addEventListener('change', function() {
    Pages.employees.previewImage(this, 'update-img-preview', 'update-upload-placeholder');
  });

  // Add Employee form
  document.getElementById('add-emp-form').addEventListener('submit', (e) => Pages.employees.submitAdd(e));

  // Update Face form
  document.getElementById('update-face-form').addEventListener('submit', (e) => Pages.employees.submitUpdateFace(e));

  // Employee Details manual log form
  document.getElementById('det-log-form').addEventListener('submit', (e) => Pages.employees.submitManualLog(e));

  // Edit Employee form
  document.getElementById('edit-emp-form').addEventListener('submit', (e) => Pages.employees.submitEditEmployee(e));

  // Employee Details analytics change triggers
  document.getElementById('det-year').addEventListener('change', () => {
    const empId = document.getElementById('det-log-emp-id').value;
    if (empId) Pages.employees.loadAnalytics(parseInt(empId));
  });
  document.getElementById('det-month').addEventListener('change', () => {
    const empId = document.getElementById('det-log-emp-id').value;
    if (empId) Pages.employees.loadAnalytics(parseInt(empId));
  });

  // Close modals on backdrop click
  document.querySelectorAll('.modal-backdrop').forEach(modal => {
    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.classList.remove('open');
    });
  });

  // Scan buttons
  document.getElementById('btn-start-cam').addEventListener('click',  () => Pages.scan.startCamera());
  document.getElementById('btn-stop-cam').addEventListener('click',   () => Pages.scan.stopCamera());
  document.getElementById('btn-capture').addEventListener('click',    () => Pages.scan.markAttendance());
  document.getElementById('btn-auto-scan').addEventListener('click',  () => Pages.scan.toggleAutoScan());

  // Report buttons
  document.getElementById('btn-fetch-report').addEventListener('click', () => Pages.reports.fetchReport());
  document.getElementById('btn-export-csv').addEventListener('click',   () => Pages.reports.exportCSV());
  document.getElementById('btn-export-excel').addEventListener('click', () => Pages.reports.exportExcel());



  // Initial routing
  const hash = location.hash.replace('#', '') || 'login';
  if (Auth.isLoggedIn()) {
    const me = Auth.getUser();
    if (me) {
      document.getElementById('sidebar-username').textContent = me.username;
      document.getElementById('sidebar-user-initial').textContent = initials(me.username);
      document.getElementById('header-username').textContent = me.username;
    }
    Router.navigate(hash === 'login' ? 'dashboard' : hash);
  } else {
    Router.navigate('login');
  }
});
