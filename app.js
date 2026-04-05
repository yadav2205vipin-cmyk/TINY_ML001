document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const previewSection = document.getElementById('preview-section');
    const imagePreview = document.getElementById('image-preview');
    const resetBtn = document.getElementById('reset-btn');
    const uploadForm = document.getElementById('upload-form');
    
    // UI States
    const emptyState = document.getElementById('empty-state');
    const loadingState = document.getElementById('loading-state');
    const resultState = document.getElementById('result-state');

    // Make drop zone interactive
    dropZone.addEventListener('click', () => fileInput.click());

    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files && files.length > 0) {
            fileInput.files = files;
            handleFileSelect(files[0]);
        }
    });

    fileInput.addEventListener('change', function() {
        if (this.files && this.files[0]) {
            handleFileSelect(this.files[0]);
        }
    });

    resetBtn.addEventListener('click', () => {
        fileInput.value = '';
        dropZone.style.display = 'flex';
        previewSection.classList.remove('active');
        showState('empty');
    });

    function handleFileSelect(file) {
        if (!file.type.match('image.*')) {
            alert('Please select an image file.');
            return;
        }

        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            dropZone.style.display = 'none';
            previewSection.classList.add('active');
            showState('empty'); // Reset results
        };
        reader.readAsDataURL(file);
    }

    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        if (!fileInput.files || fileInput.files.length === 0) return;

        const formData = new FormData();
        formData.append('file', fileInput.files[0]);

        showState('loading');

        try {
            const response = await fetch('/api/predict', {
                method: 'POST',
                body: formData
            });

            let data;
            try {
                data = await response.json();
            } catch (e) {
                if (response.status === 413) {
                    throw new Error("The image file is too large! Please upload an image smaller than 64MB.");
                } else {
                    const errorText = await response.text().catch(() => "Unknown network error");
                    throw new Error(`Server returned a critical network error (${response.status}) instead of JSON data.`);
                }
            }

            if (!response.ok) {
                throw new Error(data.error || 'Server error during inference');
            }

            renderResults(data);
            showState('result');

        } catch (error) {
            alert(`Error: ${error.message}`);
            showState('empty');
        }
    });

    function showState(stateName) {
        emptyState.classList.remove('active');
        loadingState.classList.remove('active');
        resultState.classList.remove('active');
        
        emptyState.style.display = 'none';
        loadingState.style.display = 'none';
        resultState.style.display = 'none';

        if (stateName === 'empty') {
            emptyState.style.display = 'block';
            emptyState.classList.add('active');
        } else if (stateName === 'loading') {
            loadingState.style.display = 'flex';
            loadingState.classList.add('active');
        } else if (stateName === 'result') {
            resultState.style.display = 'block';
            resultState.classList.add('active');
        }
    }

    function renderResults(data) {
        const badge = document.getElementById('status-badge');
        const resClass = document.getElementById('res-class');
        const resConf = document.getElementById('res-conf');
        const resBar = document.getElementById('res-bar');
        const uartIndicator = document.getElementById('uart-indicator');
        const uartText = document.getElementById('uart-text');

        // Text
        resClass.textContent = data.prediction;
        
        const confPct = (data.confidence * 100).toFixed(1);
        resConf.textContent = `${confPct}%`;
        
        // Trigger bar animation
        setTimeout(() => {
            resBar.style.width = `${confPct}%`;
        }, 100);

        // Styling based on result class
        // "crack", "good", "healthy", "major damage", "minor damage", "oil leak"
        const cond = data.prediction.toLowerCase();
        
        badge.className = 'status-badge';
        if (cond === 'healthy' || cond === 'good') {
            badge.textContent = 'Operational';
            badge.classList.add('status-healthy');
            resBar.style.backgroundColor = 'var(--success)';
        } else if (cond === 'minor damage' || cond === 'oil leak' || cond === 'battery_issue') {
            badge.textContent = 'Maintenance Required';
            badge.classList.add('status-warning');
            resBar.style.backgroundColor = 'var(--warning)';
        } else {
            badge.textContent = 'Critical Fault';
            badge.classList.add('status-danger');
            resBar.style.backgroundColor = 'var(--danger)';
        }

        // UART Status Update
        if (data.uart_sent === true) {
            uartIndicator.classList.add('connected');
            uartText.textContent = `Signal (0x0${data.class_id}) transmitted to FPGA via UART`;
        } else {
            uartIndicator.classList.remove('connected');
            uartText.textContent = `UART Link Offline - Prediction not transmitted`;
        }
        
        // Setup Vivado .COE Download Button
        const coeBtn = document.getElementById('download-coe-btn');
        if (data.coe_data) {
            coeBtn.style.display = 'inline-flex';
            coeBtn.onclick = () => {
                const blob = new Blob([data.coe_data], { type: 'text/plain' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'vivado_image_input.coe';
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
            };
        } else {
            coeBtn.style.display = 'none';
        }
    }
});
