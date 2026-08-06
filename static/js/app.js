/**
 * DrawHub - Client Application Logic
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

  // Setup Event Listeners
  setupEventListeners() {
    // Theme toggle
    document.getElementById('theme-toggle-btn').addEventListener('click', () => this.toggleTheme());

    // Global Search Bar input
    const searchInput = document.getElementById('global-search-input');
    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        const query = searchInput.value.trim();
        if (query) {
          this.navigateTo('explore');
          setTimeout(() => {
            document.getElementById('explore-artwork-grid').scrollIntoView({ behavior: 'smooth' });
            this.loadExploreArtworks(query);
          }, 100);
        }
      }
    });

    // Category pills filter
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

    // Drag and Drop Upload Dropzone
    const dropzone = document.getElementById('upload-dropzone');
    if (dropzone) {
      ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
          e.preventDefault();
          e.stopPropagation();
        });
      });

      ['dragenter', 'dragover'].forEach(eventName => {
        dropzone.addEventListener(eventName, () => dropzone.classList.add('dragover'));
      });

      ['dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, () => dropzone.classList.remove('dragover'));
      });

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

  // Theme Management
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
    if (icon) {
      icon.className = theme === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon';
    }
  }

  // Router
  handleRoute() {
    const hash = window.location.hash.replace('#', '') || 'home';
    this.navigateTo(hash, false);
  }

  navigateTo(viewName, updateHash = true) {
    if (updateHash) {
      window.location.hash = viewName;
    }

    this.currentView = viewName;

    // Update active nav link
    document.querySelectorAll('.nav-link').forEach(link => {
      if (link.dataset.view === viewName) {
        link.classList.add('active');
      } else {
        link.classList.remove('active');
      }
    });

    // Toggle view sections
    document.querySelectorAll('.view-section').forEach(sec => sec.classList.remove('active'));
    const targetSection = document.getElementById(`view-${viewName}`);
    if (targetSection) {
      targetSection.classList.add('active');
    }

    // Load view specific data
    if (viewName === 'home') {
      this.loadHomeData();
    } else if (viewName === 'explore') {
      this.loadExploreArtworks();
    } else if (viewName === 'dashboard') {
      this.loadDashboardData();
    } else if (viewName === 'community') {
      this.loadCommunityData();
    }
  }

  // Auth Status check
  async checkAuthStatus() {
    try {
      const res = await fetch('/api/auth/me');
      const data = await res.json();
      this.currentUser = data.user;
      this.renderUserNav();
    } catch (err) {
      console.error('Failed to fetch auth state', err);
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

      document.getElementById('nav-user-avatar').src = this.currentUser.avatar_url;
      document.getElementById('nav-user-name').textContent = this.currentUser.full_name || this.currentUser.username;
    } else {
      authButtons.style.display = 'flex';
      userMenu.style.display = 'none';
      dashboardNav.style.display = 'none';
    }
  }

  // Home View Data
  async loadHomeData() {
    try {
      const res = await fetch('/api/drawings?sort=trending');
      const data = await res.json();
      this.renderArtworkGrid('home-featured-grid', data.drawings.slice(0, 8));

      // Popular creators
      const leadRes = await fetch('/api/community/leaderboard');
      const leadData = await leadRes.json();
      this.renderHomeCreators(leadData.leaderboard.slice(0, 4));
    } catch (err) {
      console.error('Error loading home data:', err);
    }
  }

  renderHomeCreators(artists) {
    const container = document.getElementById('home-artists-grid');
    if (!container) return;

    container.innerHTML = artists.map(a => `
      <div style="background: var(--bg-card); border-radius: var(--radius-md); border: 1px solid var(--border-color); padding: 20px; text-align: center; transition: var(--transition-fast);" onmouseover="this.style.borderColor='var(--gold-primary)'" onmouseout="this.style.borderColor='var(--border-color)'">
        <img src="${a.avatar_url}" style="width: 70px; height: 70px; border-radius: 50%; border: 2px solid var(--gold-primary); margin-bottom: 12px;" alt="${a.username}">
        <h4 style="font-size: 1.05rem; font-weight: 700;">${a.full_name}</h4>
        <p style="color: var(--gold-primary); font-size: 0.85rem; font-weight: 600; margin-bottom: 10px;">@${a.username}</p>
        <p style="color: var(--text-dim); font-size: 0.8rem; margin-bottom: 16px;">${a.followers_count} Followers • ${a.total_likes} Likes</p>
        <button class="btn btn-outline btn-sm" style="width: 100%;" onclick="app.showToast('Followed @${a.username}')"><i class="fa-solid fa-user-plus"></i> Follow</button>
      </div>
    `).join('');
  }

  // Explore View Data
  async loadExploreArtworks(searchQuery = '') {
    const sortSelect = document.getElementById('sort-select');
    const sort = sortSelect ? sortSelect.value : 'trending';
    const category = this.activeCategory;

    const url = `/api/drawings?sort=${sort}&category=${encodeURIComponent(category)}&q=${encodeURIComponent(searchQuery)}`;
    try {
      const res = await fetch(url);
      const data = await res.json();
      this.renderArtworkGrid('explore-artwork-grid', data.drawings);
    } catch (err) {
      console.error('Failed to load explore drawings:', err);
    }
  }

  // Render Generic Artwork Cards Grid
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
                <img src="${d.artist_avatar || 'https://api.dicebear.com/7.x/avataaars/svg?seed=' + d.artist_username}" alt="${d.artist_username}">
                <span>${d.artist_name || '@' + d.artist_username}</span>
              </div>
              <div class="art-card-stats">
                <span><i class="fa-solid fa-heart" style="color: #FF2E93;"></i> ${d.likes_count}</span>
                <span><i class="fa-solid fa-eye" style="color: var(--gold-primary);"></i> ${d.views}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    `).join('');
  }

  // Open Artwork Detail Modal
  async openArtworkModal(drawingId) {
    try {
      const res = await fetch(`/api/drawings/${drawingId}`);
      const data = await res.json();
      if (!data.drawing) return;

      const d = data.drawing;
      this.currentModalArtwork = d;

      document.getElementById('modal-art-image').src = d.image_url;
      document.getElementById('modal-artist-avatar').src = d.artist_avatar;
      document.getElementById('modal-artist-name').textContent = d.artist_name;
      document.getElementById('modal-artist-handle').textContent = `@${d.artist_username}`;
      document.getElementById('modal-art-title').textContent = d.title;
      document.getElementById('modal-art-desc').textContent = d.description || 'No description provided.';
      document.getElementById('modal-like-count').textContent = d.likes_count;
      document.getElementById('modal-comments-count').textContent = d.comments.length;
      document.getElementById('modal-download-btn').href = d.image_url;

      // Update tags
      const tagsContainer = document.getElementById('modal-art-tags');
      const tagsList = d.tags ? d.tags.split(',') : [d.category];
      tagsContainer.innerHTML = tagsList.map(t => `<span style="background: rgba(255,215,0,0.1); color: var(--gold-primary); padding: 4px 10px; border-radius: 12px; font-size: 0.8rem; font-weight: 600;">#${t.trim()}</span>`).join('');

      // Update Like & Save button state
      const likeIcon = document.getElementById('modal-like-icon');
      likeIcon.style.color = d.is_liked ? '#FF2E93' : 'inherit';

      const saveIcon = document.getElementById('modal-save-icon');
      saveIcon.style.color = d.is_saved ? 'var(--gold-primary)' : 'inherit';

      // Update Follow button state
      const followBtn = document.getElementById('modal-follow-btn');
      followBtn.innerHTML = d.is_following_artist ? '<i class="fa-solid fa-user-check"></i> Following' : '<i class="fa-solid fa-user-plus"></i> Follow';

      // Render Comments
      this.renderModalComments(d.comments);

      document.getElementById('artwork-modal').classList.add('active');
    } catch (err) {
      console.error('Failed to open artwork modal:', err);
    }
  }

  closeArtworkModal() {
    document.getElementById('artwork-modal').classList.remove('active');
    this.currentModalArtwork = null;
  }

  renderModalComments(comments) {
    const list = document.getElementById('modal-comment-list');
    if (!comments || comments.length === 0) {
      list.innerHTML = `<p style="color: var(--text-dim); font-size: 0.9rem; text-align: center; padding: 20px 0;">No comments yet. Be the first to compliment!</p>`;
      return;
    }

    list.innerHTML = comments.map(c => `
      <div class="comment-item">
        <img src="${c.avatar_url}" style="width: 32px; height: 32px; border-radius: 50%;" alt="${c.username}">
        <div>
          <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 2px;">
            <strong style="font-size: 0.85rem; color: var(--text-main);">${c.full_name || c.username}</strong>
            <span style="font-size: 0.75rem; color: var(--text-dim);">${c.created_at}</span>
          </div>
          <p style="font-size: 0.88rem; color: var(--text-muted);">${c.content}</p>
        </div>
      </div>
    `).join('');
  }

  async handleModalLike() {
    if (!this.currentUser) return this.showAuthModal('login');
    if (!this.currentModalArtwork) return;

    try {
      const res = await fetch(`/api/drawings/${this.currentModalArtwork.id}/like`, { method: 'POST' });
      const data = await res.json();
      
      document.getElementById('modal-like-count').textContent = data.likes_count;
      const likeIcon = document.getElementById('modal-like-icon');
      likeIcon.style.color = data.is_liked ? '#FF2E93' : 'inherit';

      this.showToast(data.is_liked ? 'Added to Liked Artworks ❤️' : 'Removed from Liked Artworks');
    } catch (err) {
      console.error('Failed to toggle like:', err);
    }
  }

  async handleModalSave() {
    if (!this.currentUser) return this.showAuthModal('login');
    if (!this.currentModalArtwork) return;

    try {
      const res = await fetch(`/api/drawings/${this.currentModalArtwork.id}/save`, { method: 'POST' });
      const data = await res.json();

      const saveIcon = document.getElementById('modal-save-icon');
      saveIcon.style.color = data.is_saved ? 'var(--gold-primary)' : 'inherit';

      this.showToast(data.is_saved ? 'Saved to Your Portfolio Collection 🔖' : 'Removed from Saved Collection');
    } catch (err) {
      console.error('Failed to toggle save:', err);
    }
  }

  async handleModalFollow() {
    if (!this.currentUser) return this.showAuthModal('login');
    if (!this.currentModalArtwork) return;

    try {
      const res = await fetch(`/api/users/${this.currentModalArtwork.user_id}/follow`, { method: 'POST' });
      const data = await res.json();

      const followBtn = document.getElementById('modal-follow-btn');
      followBtn.innerHTML = data.is_following ? '<i class="fa-solid fa-user-check"></i> Following' : '<i class="fa-solid fa-user-plus"></i> Follow';

      this.showToast(data.is_following ? `Following @${this.currentModalArtwork.artist_username}` : `Unfollowed @${this.currentModalArtwork.artist_username}`);
    } catch (err) {
      console.error('Failed to toggle follow:', err);
    }
  }

  async handleCommentSubmit(event) {
    event.preventDefault();
    if (!this.currentUser) return this.showAuthModal('login');
    if (!this.currentModalArtwork) return;

    const input = document.getElementById('comment-input');
    const content = input.value.trim();
    if (!content) return;

    try {
      const res = await fetch(`/api/drawings/${this.currentModalArtwork.id}/comments`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content })
      });
      const data = await res.json();
      if (data.comment) {
        input.value = '';
        this.currentModalArtwork.comments.unshift(data.comment);
        document.getElementById('modal-comments-count').textContent = this.currentModalArtwork.comments.length;
        this.renderModalComments(this.currentModalArtwork.comments);
        this.showToast('Comment posted successfully ✨');
      }
    } catch (err) {
      console.error('Failed to add comment:', err);
    }
  }

  shareArtwork() {
    if (!this.currentModalArtwork) return;
    const shareUrl = `${window.location.origin}/#artwork-${this.currentModalArtwork.id}`;
    navigator.clipboard.writeText(shareUrl).then(() => {
      this.showToast('Artwork link copied to clipboard! 🔗');
    }).catch(() => {
      this.showToast('Sharing link prepared: ' + shareUrl);
    });
  }

  // Upload Form Handlers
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
    if (!this.currentUser) {
      this.showToast('Please log in to publish artwork');
      return this.showAuthModal('login');
    }

    const fileInput = document.getElementById('upload-file-input');
    if (!fileInput.files || fileInput.files.length === 0) {
      return this.showToast('Please select an artwork image file');
    }

    const formData = new FormData();
    formData.append('image', fileInput.files[0]);
    formData.append('title', document.getElementById('upload-title').value.trim());
    formData.append('category', document.getElementById('upload-category').value);
    formData.append('tags', document.getElementById('upload-tags').value.trim());
    formData.append('description', document.getElementById('upload-description').value.trim());

    try {
      const res = await fetch('/api/drawings', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();

      if (res.ok) {
        this.showToast('Artwork Published Successfully! 🎉');
        document.getElementById('upload-form').reset();
        document.getElementById('upload-preview-img').style.display = 'none';
        this.navigateTo('dashboard');
      } else {
        this.showToast(data.error || 'Failed to upload artwork');
      }
    } catch (err) {
      console.error('Upload failed:', err);
      this.showToast('Upload error occurred');
    }
  }

  // Dashboard Data
  async loadDashboardData() {
    if (!this.currentUser) return this.navigateTo('home');

    try {
      const res = await fetch('/api/dashboard');
      const data = await res.json();

      if (!res.ok) return;

      const u = data.user;
      document.getElementById('dash-user-avatar').src = u.avatar_url;
      document.getElementById('dash-user-fullname').textContent = u.full_name || u.username;
      document.getElementById('dash-user-handle').textContent = `@${u.username}`;
      document.getElementById('dash-user-bio').textContent = u.bio || 'No bio specified.';

      document.getElementById('stat-drawings').textContent = data.stats.total_drawings;
      document.getElementById('stat-followers').textContent = u.followers_count;
      document.getElementById('stat-likes').textContent = data.stats.total_likes;
      document.getElementById('stat-views').textContent = data.stats.total_views;

      this.renderArtworkGrid('my-drawings-grid', data.my_drawings);
      this.renderArtworkGrid('saved-drawings-grid', data.saved_drawings);

      // Render Notifications
      const notifContainer = document.getElementById('notifications-list');
      notifContainer.innerHTML = data.notifications.map(n => `
        <div style="background: var(--bg-card); border-radius: var(--radius-sm); border: 1px solid var(--border-color); padding: 14px 18px; display: flex; align-items: center; justify-content: space-between;">
          <div style="display: flex; align-items: center; gap: 12px;">
            <i class="fa-solid fa-bell" style="color: var(--gold-primary);"></i>
            <span style="font-size: 0.92rem; color: var(--text-main);">${n.text}</span>
          </div>
          <span style="font-size: 0.78rem; color: var(--text-dim);">${n.time}</span>
        </div>
      `).join('');

    } catch (err) {
      console.error('Failed to load dashboard data:', err);
    }
  }

  switchDashTab(tabName, btnElement) {
    document.querySelectorAll('#view-dashboard .pill').forEach(p => p.classList.remove('active'));
    btnElement.classList.add('active');

    document.querySelectorAll('.dash-tab-pane').forEach(pane => pane.style.display = 'none');
    document.getElementById(`dash-tab-${tabName}`).style.display = 'block';
  }

  // Community Data
  async loadCommunityData() {
    try {
      // Daily Inspiration
      const inspRes = await fetch('/api/community/daily-inspiration');
      const inspData = await inspRes.json();
      if (inspData.inspiration) {
        const insp = inspData.inspiration;
        document.getElementById('daily-inspiration-banner').innerHTML = `
          <div>
            <span style="background: var(--gold-gradient); color: black; font-weight: 800; font-size: 0.75rem; padding: 4px 12px; border-radius: 12px;">
              🌟 Daily Inspiration
            </span>
            <h2 style="font-size: 1.8rem; font-weight: 800; margin: 12px 0 8px;">${insp.title}</h2>
            <p style="color: var(--text-muted); font-size: 0.95rem; margin-bottom: 20px;">Created by <strong>@${insp.artist_username}</strong> • ${insp.category}</p>
            <button class="btn btn-gold" onclick="app.openArtworkModal(${insp.id})"><i class="fa-solid fa-eye"></i> View Artwork</button>
          </div>
          <img src="${insp.image_url}" style="width: 100%; height: 200px; object-fit: cover; border-radius: var(--radius-md); border: 1px solid var(--border-color);" alt="Daily Inspiration">
        `;
      }

      // Challenges
      const chRes = await fetch('/api/community/challenges');
      const chData = await chRes.json();
      const chGrid = document.getElementById('challenges-grid');
      chGrid.innerHTML = chData.challenges.map(c => `
        <div style="background: var(--bg-card); border-radius: var(--radius-md); border: 1px solid var(--border-color); padding: 24px;">
          <span style="background: rgba(255,215,0,0.15); color: var(--gold-primary); font-weight: 700; font-size: 0.8rem; padding: 4px 10px; border-radius: 12px;">${c.badge}</span>
          <h3 style="font-size: 1.2rem; font-weight: 800; margin: 14px 0 8px;">${c.title}</h3>
          <p style="color: var(--text-muted); font-size: 0.88rem; margin-bottom: 16px;">${c.description}</p>
          <div style="display: flex; justify-content: space-between; align-items: center; border-top: 1px solid var(--border-color); padding-top: 14px;">
            <span style="font-size: 0.8rem; color: var(--text-dim);"><i class="fa-solid fa-clock"></i> ${c.deadline}</span>
            <button class="btn btn-outline btn-sm" onclick="app.showToast('Challenge submission window open!')">Submit Entry</button>
          </div>
        </div>
      `).join('');

      // Leaderboard
      const leadRes = await fetch('/api/community/leaderboard');
      const leadData = await leadRes.json();
      const tbody = document.getElementById('leaderboard-tbody');
      tbody.innerHTML = leadData.leaderboard.map((a, idx) => `
        <tr>
          <td><span class="rank-badge rank-${idx + 1}">#${idx + 1}</span></td>
          <td style="display: flex; align-items: center; gap: 12px;">
            <img src="${a.avatar_url}" style="width: 36px; height: 36px; border-radius: 50%; border: 1px solid var(--gold-primary);" alt="${a.username}">
            <div>
              <strong style="font-size: 0.95rem; color: var(--text-main);">${a.full_name}</strong>
              <div style="font-size: 0.8rem; color: var(--gold-primary);">@${a.username}</div>
            </div>
          </td>
          <td style="font-weight: 700;">${a.followers_count}</td>
          <td>${a.artwork_count}</td>
          <td style="color: #FF2E93; font-weight: 700;">❤️ ${a.total_likes}</td>
        </tr>
      `).join('');

    } catch (err) {
      console.error('Failed to load community data:', err);
    }
  }

  // Edit Profile Modal Handlers
  openEditProfileModal() {
    if (!this.currentUser) {
      this.showToast('Please log in to edit your profile');
      return this.showAuthModal('login');
    }

    document.getElementById('edit-fullname').value = this.currentUser.full_name || '';
    document.getElementById('edit-bio').value = this.currentUser.bio || '';
    document.getElementById('edit-avatar-url').value = this.currentUser.avatar_url || '';
    document.getElementById('edit-avatar-preview').src = this.currentUser.avatar_url || `https://api.dicebear.com/7.x/avataaars/svg?seed=${this.currentUser.username}`;
    document.getElementById('edit-avatar-file').value = '';

    document.getElementById('edit-profile-modal').classList.add('active');
  }

  closeEditProfileModal() {
    document.getElementById('edit-profile-modal').classList.remove('active');
  }

  handleAvatarFilePreview(input) {
    if (input.files && input.files[0]) {
      const reader = new FileReader();
      reader.onload = (e) => {
        document.getElementById('edit-avatar-preview').src = e.target.result;
      };
      reader.readAsDataURL(input.files[0]);
    }
  }

  async handleProfileUpdate(event) {
    event.preventDefault();
    if (!this.currentUser) return;

    const fullName = document.getElementById('edit-fullname').value.trim();
    const bio = document.getElementById('edit-bio').value.trim();
    const avatarUrl = document.getElementById('edit-avatar-url').value.trim();
    const avatarFileInput = document.getElementById('edit-avatar-file');

    const formData = new FormData();
    formData.append('full_name', fullName);
    formData.append('bio', bio);
    if (avatarUrl) {
      formData.append('avatar_url', avatarUrl);
    }
    if (avatarFileInput.files && avatarFileInput.files[0]) {
      formData.append('avatar', avatarFileInput.files[0]);
    }

    try {
      const res = await fetch('/api/users/profile', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();

      if (res.ok && data.user) {
        this.currentUser = data.user;
        this.renderUserNav();
        this.closeEditProfileModal();
        this.showToast('Profile updated successfully! ✨');
        if (this.currentView === 'dashboard') {
          this.loadDashboardData();
        }
      } else {
        this.showToast(data.error || 'Failed to update profile');
      }
    } catch (err) {
      console.error('Failed to update profile:', err);
      this.showToast('Error updating profile');
    }
  }

  // Auth Modals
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

    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ login: loginInput, password })
      });
      const data = await res.json();

      if (res.ok) {
        this.currentUser = data.user;
        this.renderUserNav();
        this.closeAuthModal();
        this.showToast(`Welcome back, ${this.currentUser.full_name}! 👋`);
        this.navigateTo('dashboard');
      } else {
        this.showToast(data.error || 'Login failed');
      }
    } catch (err) {
      console.error('Login failed:', err);
    }
  }

  async handleRegister(event) {
    event.preventDefault();
    const username = document.getElementById('reg-username').value.trim();
    const email = document.getElementById('reg-email').value.trim();
    const full_name = document.getElementById('reg-fullname').value.trim();
    const password = document.getElementById('reg-password').value;

    try {
      const res = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, email, full_name, password })
      });
      const data = await res.json();

      if (res.ok) {
        this.currentUser = data.user;
        this.renderUserNav();
        this.closeAuthModal();
        this.showToast('Account Created! Welcome to DrawHub 🎉');
        this.navigateTo('dashboard');
      } else {
        this.showToast(data.error || 'Registration failed');
      }
    } catch (err) {
      console.error('Registration failed:', err);
    }
  }

  async logout() {
    await fetch('/api/auth/logout', { method: 'POST' });
    this.currentUser = null;
    this.renderUserNav();
    this.showToast('Logged out successfully');
    this.navigateTo('home');
  }

  // Toast System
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

// Global App Instance
const app = new DrawHubApp();
