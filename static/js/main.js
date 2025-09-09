/**
 * BMSIT Teacher Salary Banking System - Main JavaScript
 * Handles client-side functionality, API calls, and security features
 */

// Global configuration
const CONFIG = {
    API_BASE_URL: '/api',
    DEBOUNCE_DELAY: 300,
    SESSION_WARNING_MINUTES: 5,
    MAX_FILE_SIZE: 16 * 1024 * 1024, // 16MB
    ALLOWED_FILE_TYPES: ['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx']
};

// Global state
const App = {
    currentUser: null,
    authToken: localStorage.getItem('authToken'),
    refreshToken: localStorage.getItem('refreshToken'),
    isAuthenticated: false
};

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

/**
 * Initialize the application
 */
function initializeApp() {
    // Check authentication status
    checkAuthStatus();
    
    // Setup event listeners
    setupEventListeners();
    
    // Initialize components
    initializeComponents();
    
    // Setup security features
    setupSecurityFeatures();
    
    // Load user data if authenticated
    if (App.isAuthenticated) {
        loadUserData();
    }
}

/**
 * Check authentication status
 */
function checkAuthStatus() {
    if (App.authToken) {
        // Validate token
        validateToken();
    }
}

/**
 * Validate authentication token
 */
async function validateToken() {
    try {
        const response = await apiCall('/auth/validate', 'POST', {}, true);
        if (response.success) {
            App.isAuthenticated = true;
            App.currentUser = response.data.user;
        } else {
            clearAuthTokens();
        }
    } catch (error) {
        console.error('Token validation failed:', error);
        clearAuthTokens();
    }
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    // Login form submission
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', handleLogin);
    }
    
    // Banking form submission
    const bankingForm = document.getElementById('bankingForm');
    if (bankingForm) {
        bankingForm.addEventListener('submit', handleBankingFormSubmit);
    }
    
    // Profile form submission
    const profileForm = document.getElementById('profileForm');
    if (profileForm) {
        profileForm.addEventListener('submit', handleProfileFormSubmit);
    }
    
    // Password change form
    const passwordForm = document.getElementById('passwordForm');
    if (passwordForm) {
        passwordForm.addEventListener('submit', handlePasswordChange);
    }
    
    // File upload inputs
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', handleFileUpload);
    });
    
    // Search inputs with debounce
    const searchInputs = document.querySelectorAll('[data-search]');
    searchInputs.forEach(input => {
        input.addEventListener('input', debounce(handleSearch, CONFIG.DEBOUNCE_DELAY));
    });
    
    // Logout links
    const logoutLinks = document.querySelectorAll('[data-logout]');
    logoutLinks.forEach(link => {
        link.addEventListener('click', handleLogout);
    });
}

/**
 * Handle login form submission
 */
async function handleLogin(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    const loginType = formData.get('type') || 'teacher';
    
    const credentials = {
        type: loginType,
        [loginType === 'teacher' ? 'email' : 'username']: formData.get('email') || formData.get('username'),
        password: formData.get('password')
    };
    
    try {
        showLoading(form);
        
        const response = await apiCall('/auth/login', 'POST', credentials);
        
        if (response.success) {
            // Store tokens
            localStorage.setItem('authToken', response.data.access_token);
            localStorage.setItem('refreshToken', response.data.refresh_token);
            
            App.authToken = response.data.access_token;
            App.refreshToken = response.data.refresh_token;
            App.currentUser = response.data.user;
            App.isAuthenticated = true;
            
            // Redirect to dashboard
            window.location.href = '/dashboard';
        } else {
            showAlert('Login failed. Please check your credentials.', 'danger');
        }
    } catch (error) {
        showAlert('Login failed. Please try again.', 'danger');
        console.error('Login error:', error);
    } finally {
        hideLoading(form);
    }
}

/**
 * Handle logout
 */
async function handleLogout(event) {
    event.preventDefault();
    
    try {
        if (App.authToken) {
            await apiCall('/auth/logout', 'POST', {}, true);
        }
    } catch (error) {
        console.error('Logout error:', error);
    } finally {
        clearAuthTokens();
        window.location.href = '/';
    }
}

/**
 * Handle banking form submission
 */
async function handleBankingFormSubmit(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    const bankingData = Object.fromEntries(formData);
    
    try {
        showLoading(form);
        
        const response = await apiCall('/banking/add', 'POST', bankingData, true);
        
        if (response.success) {
            showAlert('Banking details saved successfully!', 'success');
            form.reset();
            // Reload banking details
            loadBankingDetails();
        } else {
            showAlert(response.error.message || 'Failed to save banking details', 'danger');
        }
    } catch (error) {
        showAlert('Failed to save banking details. Please try again.', 'danger');
        console.error('Banking form error:', error);
    } finally {
        hideLoading(form);
    }
}

/**
 * Handle profile form submission
 */
async function handleProfileFormSubmit(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    const profileData = Object.fromEntries(formData);
    
    try {
        showLoading(form);
        
        const response = await apiCall('/teachers/profile', 'PUT', profileData, true);
        
        if (response.success) {
            showAlert('Profile updated successfully!', 'success');
        } else {
            showAlert(response.error.message || 'Failed to update profile', 'danger');
        }
    } catch (error) {
        showAlert('Failed to update profile. Please try again.', 'danger');
        console.error('Profile form error:', error);
    } finally {
        hideLoading(form);
    }
}

/**
 * Handle password change
 */
async function handlePasswordChange(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    
    const passwordData = {
        old_password: formData.get('old_password'),
        new_password: formData.get('new_password')
    };
    
    // Validate new password confirmation
    const confirmPassword = formData.get('confirm_password');
    if (passwordData.new_password !== confirmPassword) {
        showAlert('New password and confirmation do not match', 'danger');
        return;
    }
    
    try {
        showLoading(form);
        
        const teacherId = App.currentUser.teacher_id;
        const response = await apiCall(`/teachers/${teacherId}/password`, 'PUT', passwordData, true);
        
        if (response.success) {
            showAlert('Password changed successfully!', 'success');
            form.reset();
        } else {
            showAlert(response.error.message || 'Failed to change password', 'danger');
        }
    } catch (error) {
        showAlert('Failed to change password. Please try again.', 'danger');
        console.error('Password change error:', error);
    } finally {
        hideLoading(form);
    }
}

/**
 * Handle file upload
 */
function handleFileUpload(event) {
    const input = event.target;
    const file = input.files[0];
    
    if (!file) return;
    
    // Validate file size
    if (file.size > CONFIG.MAX_FILE_SIZE) {
        showAlert('File size exceeds 16MB limit', 'danger');
        input.value = '';
        return;
    }
    
    // Validate file type
    const extension = file.name.split('.').pop().toLowerCase();
    if (!CONFIG.ALLOWED_FILE_TYPES.includes(extension)) {
        showAlert('Invalid file type. Allowed: ' + CONFIG.ALLOWED_FILE_TYPES.join(', '), 'danger');
        input.value = '';
        return;
    }
    
    // Show file info
    const fileInfo = input.parentElement.querySelector('.file-info');
    if (fileInfo) {
        fileInfo.textContent = `Selected: ${file.name} (${formatFileSize(file.size)})`;
        fileInfo.classList.add('text-success');
    }
}

/**
 * Handle search with debounce
 */
function handleSearch(event) {
    const input = event.target;
    const query = input.value.trim();
    const searchType = input.dataset.search;
    
    if (query.length >= 2) {
        performSearch(query, searchType);
    } else {
        clearSearchResults(searchType);
    }
}

/**
 * Perform search
 */
async function performSearch(query, type) {
    try {
        let endpoint;
        switch (type) {
            case 'teachers':
                endpoint = `/teachers/search?q=${encodeURIComponent(query)}`;
                break;
            case 'banking':
                endpoint = `/banking/search?q=${encodeURIComponent(query)}`;
                break;
            default:
                return;
        }
        
        const response = await apiCall(endpoint, 'GET', null, true);
        
        if (response.success) {
            displaySearchResults(response.data, type);
        }
    } catch (error) {
        console.error('Search error:', error);
    }
}

/**
 * Initialize components
 */
function initializeComponents() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Initialize modals
    const modalElements = document.querySelectorAll('.modal');
    modalElements.forEach(modalEl => {
        new bootstrap.Modal(modalEl);
    });
    
    // Initialize input masks
    initializeInputMasks();
    
    // Initialize form validation
    initializeFormValidation();
}

/**
 * Initialize input masks
 */
function initializeInputMasks() {
    // Phone number mask
    const phoneInputs = document.querySelectorAll('[data-mask="phone"]');
    phoneInputs.forEach(input => {
        input.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            if (value.length > 10) value = value.substring(0, 10);
            
            if (value.length >= 6) {
                value = value.replace(/(\d{5})(\d+)/, '$1 $2');
            }
            
            e.target.value = value;
        });
    });
    
    // Account number mask
    const accountInputs = document.querySelectorAll('[data-mask="account"]');
    accountInputs.forEach(input => {
        input.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            e.target.value = value;
        });
    });
    
    // IFSC code mask
    const ifscInputs = document.querySelectorAll('[data-mask="ifsc"]');
    ifscInputs.forEach(input => {
        input.addEventListener('input', function(e) {
            e.target.value = e.target.value.toUpperCase();
        });
    });
}

/**
 * Initialize form validation
 */
function initializeFormValidation() {
    const forms = document.querySelectorAll('.needs-validation');
    forms.forEach(form => {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
}

/**
 * Setup security features
 */
function setupSecurityFeatures() {
    // Setup session timeout warning
    setupSessionTimeout();
    
    // Setup CSRF token handling
    setupCSRFToken();
    
    // Setup secure headers
    setupSecureHeaders();
}

/**
 * Setup session timeout
 */
function setupSessionTimeout() {
    if (!App.isAuthenticated) return;
    
    let timeoutId;
    let warningId;
    
    function resetTimeout() {
        clearTimeout(timeoutId);
        clearTimeout(warningId);
        
        // Show warning 5 minutes before expiry
        warningId = setTimeout(() => {
            showSessionWarning();
        }, (24 * 60 - CONFIG.SESSION_WARNING_MINUTES) * 60 * 1000);
        
        // Auto logout after 24 hours
        timeoutId = setTimeout(() => {
            handleLogout(new Event('timeout'));
        }, 24 * 60 * 60 * 1000);
    }
    
    // Reset timeout on user activity
    ['click', 'keypress', 'scroll', 'mousemove'].forEach(event => {
        document.addEventListener(event, resetTimeout, true);
    });
    
    resetTimeout();
}

/**
 * Show session timeout warning
 */
function showSessionWarning() {
    const modal = new bootstrap.Modal(document.getElementById('sessionWarningModal'));
    modal.show();
    
    // Auto logout in 5 minutes if no activity
    setTimeout(() => {
        handleLogout(new Event('timeout'));
    }, CONFIG.SESSION_WARNING_MINUTES * 60 * 1000);
}

/**
 * API call utility
 */
async function apiCall(endpoint, method = 'GET', data = null, requireAuth = false) {
    const url = CONFIG.API_BASE_URL + endpoint;
    const headers = {
        'Content-Type': 'application/json'
    };
    
    if (requireAuth && App.authToken) {
        headers.Authorization = `Bearer ${App.authToken}`;
    }
    
    const options = {
        method,
        headers
    };
    
    if (data && method !== 'GET') {
        options.body = JSON.stringify(data);
    }
    
    try {
        const response = await fetch(url, options);
        
        // Handle token refresh if needed
        if (response.status === 401 && requireAuth && App.refreshToken) {
            const refreshed = await refreshAuthToken();
            if (refreshed) {
                // Retry the original request
                headers.Authorization = `Bearer ${App.authToken}`;
                const retryResponse = await fetch(url, { ...options, headers });
                return await retryResponse.json();
            }
        }
        
        return await response.json();
    } catch (error) {
        console.error('API call failed:', error);
        throw error;
    }
}

/**
 * Refresh authentication token
 */
async function refreshAuthToken() {
    try {
        const response = await fetch(CONFIG.API_BASE_URL + '/auth/refresh', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                refresh_token: App.refreshToken
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            App.authToken = data.data.access_token;
            localStorage.setItem('authToken', App.authToken);
            return true;
        } else {
            clearAuthTokens();
            return false;
        }
    } catch (error) {
        console.error('Token refresh failed:', error);
        clearAuthTokens();
        return false;
    }
}

/**
 * Clear authentication tokens
 */
function clearAuthTokens() {
    localStorage.removeItem('authToken');
    localStorage.removeItem('refreshToken');
    App.authToken = null;
    App.refreshToken = null;
    App.currentUser = null;
    App.isAuthenticated = false;
}

/**
 * Utility functions
 */

// Show loading state
function showLoading(element) {
    const submitBtn = element.querySelector('[type="submit"]');
    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Loading...';
    }
    element.classList.add('loading');
}

// Hide loading state
function hideLoading(element) {
    const submitBtn = element.querySelector('[type="submit"]');
    if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.innerHTML = submitBtn.dataset.originalText || 'Submit';
    }
    element.classList.remove('loading');
}

// Show alert
function showAlert(message, type = 'info') {
    const alertContainer = document.getElementById('alertContainer') || document.body;
    
    const alertEl = document.createElement('div');
    alertEl.className = `alert alert-${type} alert-dismissible fade show`;
    alertEl.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    alertContainer.insertBefore(alertEl, alertContainer.firstChild);
    
    // Auto dismiss after 5 seconds
    setTimeout(() => {
        if (alertEl.parentNode) {
            alertEl.remove();
        }
    }, 5000);
}

// Format file size
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Debounce function
function debounce(func, delay) {
    let timeoutId;
    return function (...args) {
        clearTimeout(timeoutId);
        timeoutId = setTimeout(() => func.apply(this, args), delay);
    };
}

// Setup CSRF token
function setupCSRFToken() {
    const csrfToken = document.querySelector('meta[name="csrf-token"]');
    if (csrfToken) {
        // Add CSRF token to all AJAX requests
        const originalFetch = window.fetch;
        window.fetch = function(url, options = {}) {
            if (options.method && options.method !== 'GET') {
                options.headers = options.headers || {};
                options.headers['X-CSRFToken'] = csrfToken.getAttribute('content');
            }
            return originalFetch(url, options);
        };
    }
}

// Setup secure headers
function setupSecureHeaders() {
    // Prevent console access in production
    if (!window.location.hostname.includes('localhost')) {
        console.log = console.error = console.warn = function() {};
    }
}

// Load user data
async function loadUserData() {
    try {
        const response = await apiCall('/teachers/profile', 'GET', null, true);
        if (response.success) {
            App.currentUser = { ...App.currentUser, ...response.data };
        }
    } catch (error) {
        console.error('Failed to load user data:', error);
    }
}

// Admin Navigation Update Functions
/**
 * Update navigation to show user info and hide login button for admin pages
 */
function updateAdminNavigation(user) {
    // Hide login button if it exists
    const loginLink = document.querySelector('a[href="/login"], a[href*="login"]');
    if (loginLink) {
        const loginNavItem = loginLink.closest('.nav-item');
        if (loginNavItem) {
            loginNavItem.style.display = 'none';
        }
    }
    
    // Find or create user dropdown in navigation
    const navbarNav = document.querySelector('.navbar-nav:last-child');
    if (navbarNav && !document.getElementById('navbarDropdown')) {
        const userDropdownHtml = `
            <li class="nav-item dropdown">
                <a class="nav-link dropdown-toggle" href="#" id="navbarDropdown" role="button" data-bs-toggle="dropdown" aria-expanded="false">
                    <i class="fas fa-user-circle me-1"></i>
                    ${user.full_name || user.email || user.username}
                </a>
                <ul class="dropdown-menu">
                    <li><a class="dropdown-item" href="/admin/profile">
                        <i class="fas fa-user me-2"></i>Profile
                    </a></li>
                    <li><a class="dropdown-item" href="/admin/settings">
                        <i class="fas fa-cog me-2"></i>Settings
                    </a></li>
                    <li><hr class="dropdown-divider"></li>
                    <li><a class="dropdown-item" href="#" onclick="logoutAdmin()">
                        <i class="fas fa-sign-out-alt me-2"></i>Logout
                    </a></li>
                </ul>
            </li>
        `;
        navbarNav.innerHTML = userDropdownHtml;
    }
}

/**
 * Admin logout function
 */
function logoutAdmin() {
    if (confirm('Are you sure you want to logout?')) {
        // Clear tokens
        clearAuthTokens();
        
        // Call logout API
        fetch('/api/auth/logout', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        }).finally(() => {
            // Redirect to login page
            window.location.href = '/login';
        });
    }
}

/**
 * Check admin authentication and update navigation
 */
async function checkAdminAuth() {
    const token = localStorage.getItem('authToken');
    if (!token) {
        window.location.href = '/login';
        return false;
    }
    
    try {
        const response = await fetch('/api/auth/validate', {
            method: 'POST',
            headers: {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (!data.success || data.data?.user?.user_type !== 'ADMIN') {
            clearAuthTokens();
            window.location.href = '/login';
            return false;
        }
        
        // Update navigation with user info
        updateAdminNavigation(data.data.user);
        return data.data.user;
        
    } catch (error) {
        console.error('Authentication check failed:', error);
        clearAuthTokens();
        window.location.href = '/login';
        return false;
    }
}

/**
 * Check teacher authentication and update navigation
 */
async function checkTeacherAuth() {
    const token = localStorage.getItem('authToken');
    if (!token) {
        window.location.href = '/login';
        return false;
    }
    
    try {
        const response = await fetch('/api/auth/validate', {
            method: 'POST',
            headers: {
                'Authorization': 'Bearer ' + token,
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (!data.success || data.data?.user?.user_type !== 'TEACHER') {
            clearAuthTokens();
            window.location.href = '/login';
            return false;
        }
        
        // Update navigation with user info
        updateTeacherNavigation(data.data.user);
        return data.data.user;
        
    } catch (error) {
        console.error('Authentication check failed:', error);
        clearAuthTokens();
        window.location.href = '/login';
        return false;
    }
}

/**
 * Update teacher navigation with user info
 */
function updateTeacherNavigation(user) {
    const userNameElements = document.querySelectorAll('.user-name');
    userNameElements.forEach(el => {
        el.textContent = `${user.first_name || ''} ${user.last_name || ''}`.trim() || user.email;
    });
    
    const userEmailElements = document.querySelectorAll('.user-email');
    userEmailElements.forEach(el => {
        el.textContent = user.email;
    });
    
    const userRoleElements = document.querySelectorAll('.user-role');
    userRoleElements.forEach(el => {
        el.textContent = user.designation || 'Teacher';
    });
}

// Export for testing
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        CONFIG,
        App,
        apiCall,
        showAlert,
        formatFileSize
    };
}