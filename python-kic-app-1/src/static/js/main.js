document.addEventListener('DOMContentLoaded', function () {
    // --- Element Selections ---
    const form = document.getElementById('kyc-form');
    const submitBtn = document.querySelector('.submit-btn');
    const btnText = document.querySelector('.btn-text');
    const spinner = document.querySelector('.loading-spinner');
    const messageContainer = document.getElementById('message');

    // Modal elements
    const modal = document.getElementById('camera-modal');
    const modalVideo = document.getElementById('modal-video');
    const modalCanvas = document.getElementById('modal-canvas');
    const modalCaptureBtn = document.getElementById('modal-capture-btn');
    const modalCancelBtn = document.getElementById('modal-cancel-btn');

    const openCameraButtons = document.querySelectorAll('.open-camera-btn');
    const fileInputs = document.querySelectorAll('.file-input');

    let currentTarget = null;
    let stream = null;

    // --- Modal & Camera Logic ---
    async function openModal(target) {
        currentTarget = target;
        modal.style.display = 'block';
        try {
            stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 720 } } });
            modalVideo.srcObject = stream;
        } catch (err) {
            console.error("Error accessing camera:", err);
            messageContainer.innerHTML = `<div class="message-container error">Could not access camera. Please grant permission.</div>`;
            closeModal();
        }
    }

    function closeModal() {
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
        }
        stream = null;
        modal.style.display = 'none';
        currentTarget = null;
    }

    function handleCapture() {
        if (!currentTarget) return;

        modalCanvas.width = modalVideo.videoWidth;
        modalCanvas.height = modalVideo.videoHeight;
        modalCanvas.getContext('2d').drawImage(modalVideo, 0, 0);
        const dataUrl = modalCanvas.toDataURL('image/jpeg');

        // Update preview and hidden input
        document.getElementById(`${currentTarget}-preview`).src = dataUrl;
        document.getElementById(`${currentTarget}-data`).value = dataUrl;

        // Clear file input to avoid sending both
        document.getElementById(`${currentTarget}-file`).value = '';

        closeModal();
        checkFormValidity();
    }

    // --- Event Listeners ---
    openCameraButtons.forEach(btn => {
        btn.addEventListener('click', () => openModal(btn.dataset.target));
    });

    modalCaptureBtn.addEventListener('click', handleCapture);
    modalCancelBtn.addEventListener('click', closeModal);

    fileInputs.forEach(input => {
        input.addEventListener('change', function () {
            const target = this.dataset.target;
            const file = this.files[0];

            if (file) {
                try {
                    validateFile(file);
                    const reader = new FileReader();
                    reader.onload = function (e) {
                        document.getElementById(`${target}-preview`).src = e.target.result;
                    };
                    reader.readAsDataURL(file);

                    // Clear data input to avoid sending both
                    document.getElementById(`${target}-data`).value = '';
                } catch (error) {
                    messageContainer.className = 'message-container error';
                    messageContainer.textContent = error.message;
                    messageContainer.style.display = 'block';
                    this.value = ''; // Clear the invalid file
                }
            }
            checkFormValidity();
        });
    });

    // --- Form Validation & Submission ---
    function checkFormValidity() {
        const targets = ['photo', 'id_proof_front', 'id_proof_back', 'signature'];
        const isFormValid = targets.every(target => {
            const hasFile = document.getElementById(`${target}-file`).files.length > 0;
            const hasData = document.getElementById(`${target}-data`).value !== '';
            return hasFile || hasData;
        });
        submitBtn.disabled = !isFormValid;
    }

    form.addEventListener('submit', async function (e) {
        e.preventDefault();
        submitBtn.disabled = true;
        btnText.textContent = 'Processing...';
        spinner.style.display = 'block';
        messageContainer.style.display = 'none';

        const formData = new FormData();
        const targets = ['photo', 'id_proof_front', 'id_proof_back', 'signature'];

        targets.forEach(target => {
            const fileInput = document.getElementById(`${target}-file`);
            const dataInput = document.getElementById(`${target}-data`);

            if (fileInput.files.length > 0) {
                formData.append(target, fileInput.files[0]);
            } else if (dataInput.value) {
                formData.append(target, dataInput.value);
            }
        });

        try {
            const response = await fetch('/api/upload', { method: 'POST', body: formData });
            const result = await response.json();

            if (response.ok) {
                // ... (rest of the success logic is the same as before)
                 messageContainer.className = 'message-container success';
                messageContainer.innerHTML = `<h3>KYC Details Extracted:</h3><div class="details"></div>`;
                const detailsContainer = messageContainer.querySelector('.details');
                
                const table = document.createElement('table');
                const data = result.data || {};
                const fields = ['name', 'id_type', 'id_number', 'address', 'dob', 'gender'];

                fields.forEach(field => {
                    const row = table.insertRow();
                    const cell1 = row.insertCell();
                    const cell2 = row.insertCell();
                    cell1.textContent = field.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
                    cell2.textContent = data[field] || 'Not found';
                });

                detailsContainer.appendChild(table);
                messageContainer.style.display = 'block';
                
                setTimeout(() => {
                    window.location.href = '/review?id=' + result.record_id;
                }, 5000);
            } else {
                throw new Error(result.error || 'Failed to process KYC');
            }
        } catch (error) {
            messageContainer.className = 'message-container error';
            messageContainer.textContent = error.message;
            messageContainer.style.display = 'block';
            submitBtn.disabled = false;
            btnText.textContent = 'Submit KYC';
        } finally {
            spinner.style.display = 'none';
        }
    });

    function validateFile(file) {
        const allowedTypes = ['image/jpeg', 'image/png', 'image/jpg'];
        const maxSize = 5 * 1024 * 1024; // 5MB
        if (!allowedTypes.includes(file.type)) {
            throw new Error('Invalid file type. Please upload JPG or PNG images.');
        }
        if (file.size > maxSize) {
            throw new Error('File size must be less than 5MB.');
        }
    }
});
