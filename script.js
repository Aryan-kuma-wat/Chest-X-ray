document.addEventListener('DOMContentLoaded', () => {
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('fileInput');
    const imagePreviewContainer = document.getElementById('imagePreviewContainer');
    const imagePreview = document.getElementById('imagePreview');
    const analyzeBtn = document.getElementById('analyzeBtn');
    const resetBtn = document.getElementById('resetBtn');
    const newScanBtn = document.getElementById('newScanBtn');
    
    const uploadSection = document.getElementById('uploadSection');
    const loadingSection = document.getElementById('loadingSection');
    const resultsSection = document.getElementById('resultsSection');
    const patientFormSection = document.getElementById('patientFormSection');
    
    const errorSection = document.getElementById('errorSection');
    const errorText = document.getElementById('errorText');
    
    const warningSection = document.getElementById('warningSection');
    const warningText = document.getElementById('warningText');
    
    const chartContainer = document.getElementById('chartContainer');

    // Form inputs
    const patientName = document.getElementById('patientName');
    const patientAge = document.getElementById('patientAge');
    const patientGender = document.getElementById('patientGender');
    const patientSymptoms = document.getElementById('patientSymptoms');

    // Report outputs
    const resTopDisease = document.getElementById('resTopDisease');
    const resConfidence = document.getElementById('resConfidence');
    const resRiskLevel = document.getElementById('resRiskLevel');
    
    const resStudyDetails = document.getElementById('resStudyDetails');
    const resTechnique = document.getElementById('resTechnique');
    const resFindingsText = document.getElementById('resFindingsText');
    const resImpression = document.getElementById('resImpression');
    const resRecommendations = document.getElementById('resRecommendations');
    
    // PDF outputs
    const downloadPdfBtn = document.getElementById('downloadPdfBtn');

    let currentFile = null;
    let lastReportData = null;

    // --- File Handling ---
    dropzone.addEventListener('click', () => fileInput.click());

    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.style.borderColor = 'var(--accent)';
    });

    dropzone.addEventListener('dragleave', () => {
        dropzone.style.borderColor = 'var(--border)';
    });

    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.style.borderColor = 'var(--border)';
        if (e.dataTransfer.files.length > 0) {
            handleFile(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFile(e.target.files[0]);
        }
    });

    function handleFile(file) {
        errorSection.classList.add('hidden');
        if (!file.type.startsWith('image/')) {
            showError('Please upload an image file.');
            return;
        }
        currentFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            dropzone.classList.add('hidden');
            imagePreviewContainer.classList.remove('hidden');
        };
        reader.readAsDataURL(file);
    }

    resetBtn.addEventListener('click', resetUI);
    newScanBtn.addEventListener('click', resetUI);

    function resetUI(keepError = false) {
        currentFile = null;
        fileInput.value = '';
        dropzone.classList.remove('hidden');
        imagePreviewContainer.classList.add('hidden');
        resultsSection.classList.add('hidden');
        uploadSection.classList.remove('hidden');
        patientFormSection.classList.remove('hidden');
        warningSection.classList.add('hidden');
        if (!keepError) {
            errorSection.classList.add('hidden');
        }
    }
    
    function showError(msg) {
        errorText.textContent = msg;
        errorSection.classList.remove('hidden');
        resetUI(true);
    }

    // --- API Interaction ---
    analyzeBtn.addEventListener('click', async () => {
        if (!currentFile) {
            showError('Please upload an X-Ray image.');
            return;
        }

        // Validate form
        if (!patientName.value || !patientAge.value || !patientGender.value) {
            showError('Please fill in all required patient information fields.');
            return;
        }

        // Show loading state
        uploadSection.classList.add('hidden');
        patientFormSection.classList.add('hidden');
        loadingSection.classList.remove('hidden');

        const formData = new FormData();
        formData.append('file', currentFile);
        formData.append('patient_name', patientName.value);
        formData.append('patient_age', patientAge.value);
        formData.append('patient_gender', patientGender.value);
        formData.append('patient_symptoms', patientSymptoms.value);

        try {
            const apiUrl = '/api/predict';
            console.log("Calling API:", apiUrl);
            
            const response = await fetch(apiUrl, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                let errMsg = `Server error: ${response.status}`;
                if (response.status === 400) errMsg = "Invalid image";
                else if (response.status === 404) errMsg = "API endpoint not found";
                else if (response.status === 500) errMsg = "Server error";
                
                try {
                    const errData = await response.json();
                    if (errData.detail) {
                        errMsg += ` (${errData.detail})`;
                    }
                } catch(e) {}
                throw new Error(errMsg);
            }

            const data = await response.json();
            
            // Store report data for backend PDF generation
            lastReportData = {
                patient_name: patientName.value,
                patient_age: patientAge.value,
                patient_gender: patientGender.value,
                top_prediction: data.top_prediction,
                confidence: data.confidence,
                study_details: data.study_details,
                technique: data.technique,
                findings_text: data.findings_text,
                impression: data.impression,
                risk_level: data.risk_level,
                recommendations: data.recommendations
            };
            
            displayResults(data);
            
        } catch (error) {
            showError(error.message);
        } finally {
            loadingSection.classList.add('hidden');
        }
    });

    function displayResults(data) {
        // Handle warnings
        if (data.warning) {
            warningText.textContent = data.warning;
            warningSection.classList.remove('hidden');
        } else {
            warningSection.classList.add('hidden');
        }

        // Structured Report
        resTopDisease.textContent = data.top_prediction;
        resConfidence.textContent = data.confidence;
        
        // Risk Level Badge
        resRiskLevel.textContent = data.risk_level;
        resRiskLevel.className = 'value badge';
        if (data.risk_level.toLowerCase() === 'low') {
            resRiskLevel.classList.add('risk-low');
        } else if (data.risk_level.toLowerCase() === 'medium') {
            resRiskLevel.classList.add('risk-medium');
        } else if (data.risk_level.toLowerCase() === 'high') {
            resRiskLevel.classList.add('risk-high');
        } else {
            resRiskLevel.classList.add('risk-medium'); // default
        }

        // Study Details & Technique
        resStudyDetails.textContent = data.study_details || 'Chest X-ray';
        resTechnique.textContent = data.technique || 'Deep learning analysis';

        // Structured Report Sections
        if (data.findings_text) {
            resFindingsText.innerHTML = data.findings_text.replace(/\n/g, '<br>');
        } else {
            resFindingsText.innerHTML = 'No detailed findings provided.';
        }
        
        if (data.impression) {
            resImpression.innerHTML = data.impression.replace(/\n/g, '<br>');
        } else {
            resImpression.innerHTML = 'No impression provided.';
        }
        
        if (data.recommendations) {
            resRecommendations.innerHTML = data.recommendations.replace(/\n/g, '<br>');
        } else {
            resRecommendations.innerHTML = 'No recommendations provided.';
        }

        // Render Chart
        chartContainer.innerHTML = '';
        
        // Show top 3 diseases
        const topDiseases = data.diseases.slice(0, 3);

        topDiseases.forEach(disease => {
            const percentage = (disease.probability * 100).toFixed(1);
            
            const row = document.createElement('div');
            row.className = 'bar-row';
            
            const cleanName = disease.name;
            
            row.innerHTML = `
                <div class="bar-label" title="${cleanName}">
                    ${cleanName.length > 15 ? cleanName.substring(0, 15) + '...' : cleanName}
                </div>
                <div class="bar-track">
                    <div class="bar-fill" style="width: 0%;"></div>
                </div>
                <div class="bar-value">${percentage}%</div>
            `;
            
            chartContainer.appendChild(row);
            
            // Trigger animation
            setTimeout(() => {
                row.querySelector('.bar-fill').style.width = `${percentage}%`;
            }, 50);
        });

        resultsSection.classList.remove('hidden');
    }

    // --- PDF Generation ---
    downloadPdfBtn.addEventListener('click', async () => {
        if (!lastReportData) {
            alert('No report data available to download.');
            return;
        }

        const originalText = downloadPdfBtn.innerHTML;
        downloadPdfBtn.innerHTML = 'Generating...';
        downloadPdfBtn.disabled = true;

        try {
            const response = await fetch('/api/download-report', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(lastReportData)
            });

            if (!response.ok) {
                throw new Error('Failed to generate PDF on server');
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = `AI_Radiology_Report_${lastReportData.patient_name.replace(/\s+/g, '_')}.pdf`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            a.remove();
        } catch (error) {
            console.error('PDF Generation Error:', error);
            alert('Failed to generate PDF report.');
        } finally {
            downloadPdfBtn.innerHTML = originalText;
            downloadPdfBtn.disabled = false;
        }
    });
});
