document.addEventListener('DOMContentLoaded', function() {
    const uploadZones = document.querySelectorAll('.upload-zone');
    
    uploadZones.forEach(zone => {
        const fileInput = zone.querySelector('input[type="file"]');
        
        zone.addEventListener('click', () => {
            if (fileInput) fileInput.click();
        });
        
        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('dragover');
        });
        
        zone.addEventListener('dragleave', () => {
            zone.classList.remove('dragover');
        });
        
        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('dragover');
            
            if (fileInput && e.dataTransfer.files.length) {
                fileInput.files = e.dataTransfer.files;
                updateFileDisplay(zone, e.dataTransfer.files[0]);
            }
        });
        
        if (fileInput) {
            fileInput.addEventListener('change', () => {
                if (fileInput.files.length) {
                    updateFileDisplay(zone, fileInput.files[0]);
                }
            });
        }
    });
    
    function updateFileDisplay(zone, file) {
        const icon = zone.querySelector('i');
        const text = zone.querySelector('p');
        
        if (icon) icon.className = 'fas fa-file-alt';
        if (text) text.textContent = file.name;
    }
    
    const copyButtons = document.querySelectorAll('.copy-btn');
    copyButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            const targetId = this.dataset.target;
            const targetElement = document.getElementById(targetId);
            
            if (targetElement) {
                const text = targetElement.textContent || targetElement.value;
                navigator.clipboard.writeText(text).then(() => {
                    const originalIcon = this.innerHTML;
                    this.innerHTML = '<i class="fas fa-check"></i>';
                    setTimeout(() => {
                        this.innerHTML = originalIcon;
                    }, 2000);
                });
            }
        });
    });
    
    const togglePasswordBtns = document.querySelectorAll('.toggle-password');
    togglePasswordBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            const targetId = this.dataset.target;
            const targetElement = document.getElementById(targetId);
            
            if (targetElement) {
                if (targetElement.type === 'password') {
                    targetElement.type = 'text';
                    this.innerHTML = '<i class="fas fa-eye-slash"></i>';
                } else {
                    targetElement.type = 'password';
                    this.innerHTML = '<i class="fas fa-eye"></i>';
                }
            }
        });
    });
    
    const toggleSecretBtns = document.querySelectorAll('.toggle-secret');
    toggleSecretBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            const secretValue = this.closest('.secret-display').querySelector('.secret-value');
            const fullValue = secretValue.dataset.full;
            
            if (secretValue.textContent.includes('*')) {
                secretValue.textContent = fullValue;
                this.innerHTML = '<i class="fas fa-eye-slash"></i>';
            } else {
                secretValue.textContent = '****************************';
                this.innerHTML = '<i class="fas fa-eye"></i>';
            }
        });
    });
    
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.transition = 'opacity 0.3s ease';
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
    });
    
    const userTypeInputs = document.querySelectorAll('input[name="user_type"]');
    const orgFields = document.getElementById('organization-fields');
    
    userTypeInputs.forEach(input => {
        input.addEventListener('change', function() {
            if (orgFields) {
                if (this.value === 'student') {
                    orgFields.style.display = 'none';
                } else {
                    orgFields.style.display = 'block';
                }
            }
        });
    });
});
