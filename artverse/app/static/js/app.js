/**
 * DrawHub - Client Application Logic (SQLAlchemy & Flask-Login Backend)
 */

class DrawHubApp {
  constructor() {
    this.currentUser = null;
    this.currentView = 'home';
    this.activeCategory = 'All';
    this.currentModalArtwork = null;

    this.init();
  }

  async init() {
    this.setupEventListeners();
    this.setupTheme();
    await this.checkAuthStatus();
    this.handleRoute();

    window.addEventListener('hashchange', () => this.handleRoute());
  }

  setupEventListeners() {
    document.getElementById('theme-toggle-btn').addEventListener('click', () => this.toggleTheme());

    const searchInput = document.getElementById('global-search-input');
    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        const query = searchInput.value.trim();
        if (query) {
          this.navigateTo('explore');
          setTimeout(() => {
            this.loadExploreArtworks(query);
          }, 100);
        }
      }
    });

    const pillContainer = document.getElementById('category-pills');
    if (pillContainer) {
      pillContainer.addEventListener('click', (e) => {
        const btn = e.target.closest('.pill');
        if (btn) {
          pillContainer.querySelectorAll('.pill').forEach(p => p.classList.remove('active'));
          btn.classList.add('active');
          this.activeCategory = btn.dataset.category || 'All';
          this.loadExploreArtworks();
        }
      });
    }

    const dropzone = document.getElementById('upload-dropzone');
    if (dropzone) {
      ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(evt => {
        dropzone.addEventListener(evt, (e) => { e.preventDefault(); e.stopPropagation(); });
      });

      ['dragenter', 'dragover'].forEach(evt => dropzone.addEventListener(evt, () => dropzone.classList.add('dragover')));
      ['dragleave', 'drop'].forEach(evt => dropzone.addEventListener(evt, () => dropzone.classList.remove('dragover')));

      dropzone.addEventListener('drop', (e) => {
        const files = e.dataTransfer.files;
        if (files.length > 0) {
          const input = document.getElementById('upload-file-input');
          input.files = files;
          this.handleFilePreview(input);
        }
      });
    }
  }

  setupTheme() {
    const savedTheme = localStorage.getItem('drawhub_theme') || 'dark';
    document.documentElement.setAttribute('data-theme', savedTheme);
    this.updateThemeIcon(savedTheme);
  }

  toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('drawhub_theme', newTheme);
    this.updateThemeIcon(newTheme);
    this.showToast(`Switched to ${newTheme.toUpperCase()} theme`);
  }

  updateThemeIcon(theme) {
    const icon = document.querySelector('#theme-toggle-btn i');
    if (icon) icon.className = theme === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon';
  }

  handleRoute() {
    const hash = window.location.hash.replace('#', '') || 'home';
    this.navigateTo(hash, false);
  }

  navigateTo(viewName, updateHash = true) {
    if (updateHash) window.location.hash = viewName;
    this.currentView = viewName;

    document.querySelectorAll('.nav-link').forEach(link => {
      link.classList.toggle('active', link.dataset.view === viewName);
    });

    document.querySelectorAll('.view-section').forEach(sec => sec.classList.remove('active'));
    const targetSection = document.getElementById(`view-${viewName}`);
    if (targetSection) targetSection.classList.add('active');

    if (viewName === 'home') this.loadHomeData();
    else if (viewName === 'explore') this.loadExploreArtworks();
    else if (viewName === 'dashboard') this.loadDashboardData();
    else if (viewName === 'community') this.loadCommunityData();
  }

  async checkAuthStatus() {
    try {
      const res = await fetch('/api/auth/me');
      const data = await res.json();
      this.currentUser = data.user;
      this.renderUserNav();
    } catch (err) {
      console.error('Auth state error', err);
    }
  }

  renderUserNav() {
    const authButtons = document.getElementById('auth-buttons');
    const userMenu = document.getElementById('user-menu');
    const dashboardNav = document.getElementById('dashboard-nav-link');

    if (this.currentUser) {
      authButtons.style.display = 'none';
      userMenu.style.display = 'flex';
      dashboardNav.style.display = 'block';

      document.getElementById('nav-user-avatar').src = this.currentUser.profile_image;
      document.getElementById('nav-user-name').textContent = this.currentUser.username;
    } else {
      authButtons.style.display = 'flex';
      userMenu.style.display = 'none';
      dashboardNav.style.display = 'none';
    }
  }

  async loadHomeData() {
    try {
      const res = await fetch('/drawings');
      const data = await res.json();
      this.renderArtworkGrid('home-featured-grid', data.drawings.slice(0, 8));
    } catch (err) {
      console.error('Home load error:', err);
    }
  }

  async loadExploreArtworks(searchQuery = '') {
    const category = this.activeCategory;
    const url = `/drawings?category=${encodeURIComponent(category)}&search=${encodeURIComponent(searchQuery)}`;
    try {
      const res = await fetch(url);
      const data = await res.json();
      this.renderArtworkGrid('explore-artwork-grid', data.drawings);
    } catch (err) {
      console.error('Explore load error:', err);
    }
  }

  renderArtworkGrid(containerId, drawings) {
    const container = document.getElementById(containerId);
    if (!container) return;

    if (!drawings || drawings.length === 0) {
      container.innerHTML = `
        <div style="grid-column: 1 / -1; text-align: center; padding: 60px 20px; background: var(--bg-card); border-radius: var(--radius-md); border: 1px dashed var(--border-color);">
          <i class="fa-solid fa-paintbrush" style="font-size: 2.5rem; color: var(--gold-primary); margin-bottom: 12px;"></i>
          <h3>No Artworks Found</h3>
          <p style="color: var(--text-muted);">Try choosing another category or keyword.</p>
        </div>
      `;
      return;
    }

    container.innerHTML = drawings.map(d => `
      <div class="art-card" onclick="app.openArtworkModal(${d.id})">
        <div class="art-card-img-wrapper">
          <img src="${d.image_url}" alt="${d.title}" loading="lazy">
          <div class="art-card-overlay">
            <h3 class="art-card-title">${d.title}</h3>
            <div class="art-card-meta">
              <div class="art-card-artist">
                <img src="${d.artist_avatar}" alt="${d.artist_username}">
                <span>@${d.artist_username}</span>
              </div>
              <div style="font-weight: 700; color: #FF2E93;">
                ❤️ ${d.likes_count}
              </div>
            </div>
          </div>
        </div>
      </div>
    `).join('');
  }

  async openArtworkModal(drawingId) {
    try {
      const res = await fetch(`/drawings/${drawingId}`);
      const data = await res.json();
      if (!data.drawing) return;

      const d = data.drawing;
      this.currentModalArtwork = d;

      document.getElementById('modal-art-image').src = d.image_url;
      document.getElementById('modal-artist-avatar').src = d.artist_avatar;
      document.getElementById('modal-artist-name').textContent = `@${d.artist_username}`;
      document.getElementById('modal-artist-handle').textContent = d.category;
      document.getElementById('modal-art-title').textContent = d.title;
      document.getElementById('modal-art-desc').textContent = d.description || 'No description provided.';
      document.getElementById('modal-like-count').textContent = d.likes_count;
      document.getElementById('modal-comments-count').textContent = d.comments.length;
      document.getElementById('modal-download-btn').href = d.image_url;

      const likeIcon = document.getElementById('modal-like-icon');
      likeIcon.style.color = d.is_liked ? '#FF2E93' : 'inherit';

      // Toggle edit/delete actions for drawing owner
      const ownerActions = document.getElementById('modal-owner-actions');
      if (this.currentUser && this.currentUser.id === d.user_id) {
        ownerActions.style.display = 'flex';
      } else {
        ownerActions.style.display = 'none';
      }

      this.renderModalComments(d.comments);
      document.getElementById('artwork-modal').classList.add('active');
    } catch (err) {
      console.error('Modal error:', err);
    }
  }

  closeArtworkModal() {
    document.getElementById('artwork-modal').classList.remove('active');
    this.currentModalArtwork = null;
  }

  renderModalComments(comments) {
    const list = document.getElementById('modal-comment-list');
    if (!comments || comments.length === 0) {
      list.innerHTML = `<p style="color: var(--text-dim); font-size: 0.9rem; text-align: center; padding: 20px 0;">No comments yet. Be the first to comment!</p>`;
      return;
    }

    list.innerHTML = comments.map(c => `
      <div class="comment-item">
        <img src="${c.avatar_url}" style="width: 32px; height: 32px; border-radius: 50%;" alt="${c.username}">
        <div>
          <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 2px;">
            <strong style="font-size: 0.85rem; color: var(--text-main);">@${c.username}</strong>
            <span style="font-size: 0.75rem; color: var(--text-dim);">${c.created_at}</span>
          </div>
          <p style="font-size: 0.88rem; color: var(--text-muted);">${c.comment}</p>
        </div>
      </div>
    `).join('');
  }

  async handleModalLike() {
    if (!this.currentUser) return this.showAuthModal('login');
    if (!this.currentModalArtwork) return;

    try {
      const res = await fetch(`/drawings/${this.currentModalArtwork.id}/like`, { method: 'POST' });
      const data = await res.json();
      
      document.getElementById('modal-like-count').textContent = data.likes_count;
      document.getElementById('modal-like-icon').style.color = data.is_liked ? '#FF2E93' : 'inherit';
      this.showToast(data.is_liked ? 'Liked artwork ❤️' : 'Unliked artwork');
    } catch (err) {
      console.error('Like error:', err);
    }
  }

  async handleCommentSubmit(event) {
    event.preventDefault();
    if (!this.currentUser) return this.showAuthModal('login');
    if (!this.currentModalArtwork) return;

    const input = document.getElementById('comment-input');
    const comment = input.value.trim();
    if (!comment) return;

    try {
      const res = await fetch(`/drawings/${this.currentModalArtwork.id}/comment`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ comment })
      });
      const data = await res.json();
      if (data.comment) {
        input.value = '';
        this.currentModalArtwork.comments.unshift(data.comment);
        document.getElementById('modal-comments-count').textContent = this.currentModalArtwork.comments.length;
        this.renderModalComments(this.currentModalArtwork.comments);
        this.showToast('Comment posted! ✨');
      }
    } catch (err) {
      console.error('Comment error:', err);
    }
  }

  async handleDeleteDrawing() {
    if (!this.currentModalArtwork) return;
    if (!confirm(`Are you sure you want to delete "${this.currentModalArtwork.title}"?`)) return;

    try {
      const res = await fetch(`/drawings/${this.currentModalArtwork.id}`, { method: 'DELETE' });
      if (res.ok) {
        this.showToast('Drawing deleted successfully');
        this.closeArtworkModal();
        this.loadDashboardData();
        this.loadExploreArtworks();
      }
    } catch (err) {
      console.error('Delete error:', err);
    }
  }

  openEditDrawingModal() {
    if (!this.currentModalArtwork) return;
    const newTitle = prompt('Edit Title:', this.currentModalArtwork.title);
    if (!newTitle) return;
    const newDesc = prompt('Edit Description:', this.currentModalArtwork.description);

    fetch(`/drawings/${this.currentModalArtwork.id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: newTitle, description: newDesc })
    }).then(res => res.json()).then(data => {
      if (data.drawing) {
        this.showToast('Drawing updated!');
        this.openArtworkModal(this.currentModalArtwork.id);
      }
    });
  }

  handleFilePreview(input) {
    if (input.files && input.files[0]) {
      const reader = new FileReader();
      reader.onload = (e) => {
        const preview = document.getElementById('upload-preview-img');
        preview.src = e.target.result;
        preview.style.display = 'block';
      };
      reader.readAsDataURL(input.files[0]);
    }
  }

  async handleUploadSubmit(event) {
    event.preventDefault();
    if (!this.currentUser) return this.showAuthModal('login');

    const fileInput = document.getElementById('upload-file-input');
    if (!fileInput.files || fileInput.files.length === 0) {
      return this.showToast('Please select a PNG, JPG, or JPEG file');
    }

    const formData = new FormData();
    formData.append('image', fileInput.files[0]);
    formData.append('title', document.getElementById('upload-title').value.trim());
    formData.append('category', document.getElementById('upload-category').value);
    formData.append('description', document.getElementById('upload-description').value.trim());

    try {
      const res = await fetch('/drawings', { method: 'POST', body: formData });
      const data = await res.json();
      if (res.ok) {
        this.showToast('Artwork Published Successfully! 🎉');
        document.getElementById('upload-form').reset();
        document.getElementById('upload-preview-img').style.display = 'none';
        this.navigateTo('dashboard');
      } else {
        this.showToast(data.error || 'Upload failed');
      }
    } catch (err) {
      console.error('Upload error:', err);
    }
  }

  async loadDashboardData() {
    if (!this.currentUser) return this.navigateTo('home');

    try {
      const res = await fetch('/profile');
      const data = await res.json();
      if (!res.ok) return;

      const p = data.profile;
      document.getElementById('dash-user-avatar').src = p.profile_image;
      document.getElementById('dash-user-fullname').textContent = p.username;
      document.getElementById('dash-user-handle').textContent = p.email;
      document.getElementById('dash-user-bio').textContent = p.bio || 'No bio specified.';

      document.getElementById('stat-drawings').textContent = p.total_drawings;
      document.getElementById('stat-likes').textContent = p.total_likes;

      this.renderArtworkGrid('my-drawings-grid', p.drawings);
    } catch (err) {
      console.error('Dashboard load error:', err);
    }
  }

  async loadCommunityData() {
    try {
      const res = await fetch('/drawings');
      const data = await res.json();
      this.renderArtworkGrid('community-drawings-grid', data.drawings);
    } catch (err) {
      console.error('Community load error:', err);
    }
  }

  openEditProfileModal() {
    const newBio = prompt('Update Profile Bio:', this.currentUser ? this.currentUser.bio : '');
    if (newBio === null) return;

    fetch('/profile', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ bio: newBio })
    }).then(res => res.json()).then(data => {
      if (data.user) {
        this.currentUser = data.user;
        this.showToast('Profile updated!');
        this.loadDashboardData();
      }
    });
  }

  showAuthModal(mode = 'login') {
    document.getElementById('auth-modal').classList.add('active');
    this.switchAuthMode(mode);
  }

  closeAuthModal() {
    document.getElementById('auth-modal').classList.remove('active');
  }

  switchAuthMode(mode) {
    const loginForm = document.getElementById('login-form');
    const regForm = document.getElementById('register-form');
    const title = document.getElementById('auth-modal-title');

    if (mode === 'login') {
      loginForm.style.display = 'block';
      regForm.style.display = 'none';
      title.textContent = 'Welcome Back to DrawHub';
    } else {
      loginForm.style.display = 'none';
      regForm.style.display = 'block';
      title.textContent = 'Join the DrawHub Community';
    }
  }

  async handleLogin(event) {
    event.preventDefault();
    const loginInput = document.getElementById('login-input').value.trim();
    const password = document.getElementById('login-password').value;
    const remember = document.getElementById('login-remember').checked;

    try {
      const res = await fetch('/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ login: loginInput, password, remember })
      });
      const data = await res.json();

      if (res.ok) {
        this.currentUser = data.user;
        this.renderUserNav();
        this.closeAuthModal();
        this.showToast(`Welcome back, ${this.currentUser.username}! 👋`);
        this.navigateTo('dashboard');
      } else {
        this.showToast(data.error || 'Login failed');
      }
    } catch (err) {
      console.error('Login error:', err);
    }
  }

  async handleRegister(event) {
    event.preventDefault();
    const username = document.getElementById('reg-username').value.trim();
    const email = document.getElementById('reg-email').value.trim();
    const password = document.getElementById('reg-password').value;
    const confirm_password = document.getElementById('reg-confirm-password').value;

    try {
      const res = await fetch('/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, email, password, confirm_password })
      });
      const data = await res.json();

      if (res.ok) {
        this.currentUser = data.user;
        this.renderUserNav();
        this.closeAuthModal();
        this.showToast('Account Created! Welcome to DrawHub 🎉');
        this.navigateTo('dashboard');
      } else {
        const msg = data.details ? Object.values(data.details).join('. ') : (data.error || 'Registration failed');
        this.showToast(msg);
      }
    } catch (err) {
      console.error('Register error:', err);
    }
  }

  async logout() {
    await fetch('/logout', { method: 'GET' });
    this.currentUser = null;
    this.renderUserNav();
    this.showToast('Logged out successfully');
    this.navigateTo('home');
  }

  showToast(message) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerHTML = `<i class="fa-solid fa-circle-check" style="color: var(--gold-primary);"></i> <span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100px)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(() => toast.remove(), 300);
    }, 3500);
  }
}

const app = new DrawHubApp();
