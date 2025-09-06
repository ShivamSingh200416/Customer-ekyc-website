document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('kyc-form');
    const submitBtn = document.querySelector('.submit-btn');
    const btnText = document.querySelector('.btn-text');
    const spinner = document.querySelector('.loading-spinner');
    const messageContainer = document.getElementById('message');
    const geolocationInput = document.getElementById('geolocation-input');
    const progressBar = document.getElementById('progress-bar');

    const modal = document.getElementById('camera-modal');
    const modalVideo = document.getElementById('modal-video');
    const modalCanvas = document.getElementById('modal-canvas');
    const modalCaptureBtn = document.getElementById('modal-capture-btn');
    const modalCancelBtn = document.getElementById('modal-cancel-btn');

    let activeCameraGroup = null;
    let stream = null;
    let currentStep = 1;
    const totalSteps = 4;

    const PDF_ICON_SRC = 'data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0iIzAwN2JmZiIgd2lkdGg9IjY0cHgiIGhlaWdodD0iNjRweCI+PHBhdGggZD0iTTEzLjE3MiAxMkw4IDIwLjE3MiAxMC44MjggMjMgMTYgMTQuODI4IDE4LjE3MiAxN0gxNnYtMi4xNzJMMTMLjE3MiAxMnpNNCAyYy0xLjEgMC0yIC45LTIgMnYxNmMwIDEuMS45IDIgMiAyaDE2YzEuMSAwIDItLjkgMi0yVjhsLTYtNkg0em0zIDZoNnYtMmgtNnYyem0wIDRoNnYtMmgtNnYyem0wIDRoMnYtMmgtMnYyem0xMC4yNS0yLjVjLS40MSAwLS43NS4zNC0uNzUuNzVzLjM0Ljc1Ljc1Ljc1Ljc1LS4zNC43NS0uNzUtLjM0LS43NS0uNzUtLjc1eiIvPjwvc3ZnPg==';

    function updateProgressBar() {
        const progress = ((currentStep - 1) / (totalSteps - 1)) * 100;
        progressBar.style.width = `${progress}%`;
    }

    function showStep(step) {
        document.querySelectorAll('.form-step').forEach(el => el.classList.remove('active'));
        document.getElementById(`step-${step}`).classList.add('active');
        currentStep = step;
        updateProgressBar();
        checkFormValidity();
    }

    document.querySelectorAll('.next-step').forEach(btn => {
        btn.addEventListener('click', () => {
            if (validateStep(currentStep)) {
                showStep(currentStep + 1);
            }
        });
    });

    document.querySelectorAll('.prev-step').forEach(btn => {
        btn.addEventListener('click', () => showStep(currentStep - 1));
    });

    function validateStep(step) {
        const stepElement = document.getElementById(`step-${step}`);
        const uploadItem = stepElement.querySelector('.upload-item');
        if (!uploadItem) return true;

        const fileInput = uploadItem.querySelector('.file-input');
        const dataInput = uploadItem.querySelector('.data-input');
        const isValid = (fileInput.files.length > 0 && !fileInput.disabled) || (dataInput.value !== '' && !dataInput.disabled);
        
        if (!isValid) {
            messageContainer.className = 'message-container error';
            messageContainer.textContent = 'Please upload the required document for this step.';
            messageContainer.style.display = 'block';
        } else {
            messageContainer.style.display = 'none';
        }
        return isValid;
    }

    function setSectionState(groupElement, state) {
        const uploadBtn = groupElement.querySelector('.upload-btn');
        const cameraBtn = groupElement.querySelector('.open-camera-btn');
        const retakeBtn = groupElement.querySelector('.retake-btn');
        if (state === 'preview') {
            uploadBtn.style.display = 'none';
            cameraBtn.style.display = 'none';
            retakeBtn.style.display = 'inline-block';
        } else { // initial state
            uploadBtn.style.display = 'inline-block';
            cameraBtn.style.display = 'inline-block';
            retakeBtn.style.display = 'none';
        }
    }

    async function openModal(groupElement) {
        activeCameraGroup = groupElement;
        modal.style.display = 'flex';
        try {
            stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 720 } } });
            modalVideo.srcObject = stream;
        } catch (err) {
            console.error("Camera Error:", err);
            messageContainer.innerHTML = `<div class="message-container error">Could not access camera. Please grant permission.</div>`;
            closeModal();
        }
    }

    function closeModal() {
        if (stream) stream.getTracks().forEach(track => track.stop());
        modal.style.display = 'none';
        activeCameraGroup = null;
    }

    function handleCapture() {
        if (!activeCameraGroup) return;
        const dataInput = activeCameraGroup.querySelector('.data-input');
        const fileInput = activeCameraGroup.querySelector('.file-input');

        modalCanvas.width = modalVideo.videoWidth;
        modalCanvas.height = modalVideo.videoHeight;
        modalCanvas.getContext('2d').drawImage(modalVideo, 0, 0);
        const dataUrl = modalCanvas.toDataURL('image/jpeg');

        activeCameraGroup.querySelector('.preview-image').src = dataUrl;
        dataInput.value = dataUrl;
        dataInput.disabled = false;
        fileInput.value = '';
        fileInput.disabled = true;

        setSectionState(activeCameraGroup, 'preview');
        closeModal();
        checkFormValidity();
    }

    document.querySelectorAll('.upload-item').forEach(groupElement => {
        const previewImageEl = groupElement.querySelector('.preview-image');
        const fileInput = groupElement.querySelector('.file-input');
        const dataInput = groupElement.querySelector('.data-input');

        previewImageEl.setAttribute('data-placeholder', previewImageEl.src);

        groupElement.querySelector('.upload-btn').addEventListener('click', () => fileInput.click());
        groupElement.querySelector('.open-camera-btn').addEventListener('click', () => openModal(groupElement));

        groupElement.querySelector('.retake-btn').addEventListener('click', () => {
            previewImageEl.src = previewImageEl.dataset.placeholder;
            fileInput.value = '';
            fileInput.disabled = false;
            dataInput.value = '';
            dataInput.disabled = true;
            setSectionState(groupElement, 'initial');
            checkFormValidity();
        });

        fileInput.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                try {
                    validateFile(file);
                    if (file.type === 'application/pdf') {
                        previewImageEl.src = PDF_ICON_SRC;
                    } else {
                        const reader = new FileReader();
                        reader.onload = (e) => { previewImageEl.src = e.target.result; };
                        reader.readAsDataURL(file);
                    }
                    dataInput.value = '';
                    dataInput.disabled = true;
                    this.disabled = false;
                    setSectionState(groupElement, 'preview');
                    checkFormValidity();
                } catch (error) {
                    messageContainer.className = 'message-container error';
                    messageContainer.textContent = error.message;
                    this.value = '';
                }
            }
        });
    });

    modalCaptureBtn.addEventListener('click', handleCapture);
    modalCancelBtn.addEventListener('click', closeModal);

    function checkFormValidity() {
        const requiredGroups = ['photo', 'id_proof_front', 'id_proof_back'];
        const allRequiredValid = [...document.querySelectorAll('.upload-item')].filter(group => {
            const groupName = group.getAttribute('data-group');
            return requiredGroups.includes(groupName);
        }).every(group => {
            const fileInput = group.querySelector('.file-input');
            const dataInput = group.querySelector('.data-input');
            return (fileInput.files.length > 0 && !fileInput.disabled) || (dataInput.value !== '' && !dataInput.disabled);
        });
        submitBtn.disabled = !allRequiredValid;
    }

    async function getGeolocation() {
        if ('geolocation' in navigator) {
            try {
                const position = await new Promise((resolve, reject) => {
                    navigator.geolocation.getCurrentPosition(resolve, reject, {
                        enableHighAccuracy: true,
                        timeout: 10000,
                        maximumAge: 0
                    });
                });
                const { latitude, longitude } = position.coords;
                geolocationInput.value = JSON.stringify({ latitude, longitude });
            } catch (error) {
                console.error('Geolocation Error:', error);
            }
        } else {
            console.warn('Geolocation is not supported by this browser.');
        }
    }

    form.addEventListener('submit', async function (e) {
        e.preventDefault();
        const requiredGroups = ['photo', 'id_proof_front', 'id_proof_back'];
        const allRequiredValid = [...document.querySelectorAll('.upload-item')].filter(group => {
            const groupName = group.getAttribute('data-group');
            return requiredGroups.includes(groupName);
        }).every(group => {
            const fileInput = group.querySelector('.file-input');
            const dataInput = group.querySelector('.data-input');
            return (fileInput.files.length > 0 && !fileInput.disabled) || (dataInput.value !== '' && !dataInput.disabled);
        });
        
        if (!allRequiredValid) {
            messageContainer.className = 'message-container error';
            messageContainer.textContent = 'Please upload Photo, ID Front, and ID Back before submitting.';
            messageContainer.style.display = 'block';
            return;
        }

        submitBtn.disabled = true;
        btnText.textContent = 'Processing...';
        spinner.style.display = 'block';
        const formData = new FormData(form);

        try {
            console.log('Submitting form data...');
            
            // Add timeout and better error handling for fetch
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 30000); // 30 second timeout
            
            const response = await fetch('/api/upload', { 
                method: 'POST', 
                body: formData,
                signal: controller.signal
            });
            
            clearTimeout(timeoutId);
            console.log('Response status:', response.status);
            
            if (!response.ok) {
                let errorText;
                try {
                    errorText = await response.text();
                } catch (e) {
                    errorText = `HTTP ${response.status} ${response.statusText}`;
                }
                console.error('Server error response:', errorText);
                throw new Error(`Server error: ${response.status} - ${errorText}`);
            }
            
            const result = await response.json();
            console.log('Success result:', result);
            
            if (result.success) {
                messageContainer.className = 'message-container success';
                messageContainer.innerHTML = `<h3>Dear customer your eKYC is completed thank you</h3>`;
                messageContainer.style.display = 'block';
                setTimeout(() => { 
                    window.location.href = '/success?id=' + result.record_id; 
                }, 2000);
            } else {
                throw new Error(result.error || 'Submission failed');
            }
        } catch (error) {
            console.error('Form submission error:', error);
            messageContainer.className = 'message-container error';
            
            // Provide more specific error messages
            if (error.name === 'AbortError') {
                messageContainer.textContent = 'Request timed out. Please check your connection and try again.';
            } else if (error.message.includes('Failed to fetch')) {
                messageContainer.textContent = 'Cannot connect to server. Please ensure the server is running and try again.';
            } else {
                messageContainer.textContent = `Error: ${error.message}`;
            }
            
            messageContainer.style.display = 'block';
            submitBtn.disabled = false;
            btnText.textContent = 'Submit KYC';
        } finally {
            spinner.style.display = 'none';
        }
    });

    function validateFile(file) {
        const allowed = ['image/jpeg', 'image/png', 'application/pdf'];
        const maxSize = 10 * 1024 * 1024; // 10MB
        if (!allowed.includes(file.type)) throw new Error('Invalid file type. Use JPG, PNG, or PDF.');
        if (file.size > maxSize) throw new Error('File size must be under 10MB.');
    }

    // Initial setup
    getGeolocation();
    updateProgressBar();
    showStep(1);
});