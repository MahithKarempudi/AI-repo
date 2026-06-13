// Aura Search Frontend State Controller
document.addEventListener('DOMContentLoaded', () => {
    
    // UI State variables
    const state = {
        activeTab: 'search-tab',
        documents: [],
        systemStatus: {
            chroma_dir: '',
            embedding_model: '',
            gemini_configured: false,
            huggingface_configured: false
        },
        selectedFile: null
    };

    // Sub-titles for tabs
    const subtitles = {
        'search-tab': 'Retrieve context from unstructured files via vector similarity',
        'insights-tab': 'Run retrieval-augmented LLM generation for contextual answers',
        'documents-tab': 'Manage unstructured text files, logs, and PDF collections',
        'settings-tab': 'Configure external LLM providers and secret tokens'
    };

    /* --- DOM Elements --- */
    // Tab switching
    const menuButtons = document.querySelectorAll('.menu-item');
    const tabPanels = document.querySelectorAll('.tab-panel');
    const viewTitle = document.getElementById('view-title');
    const viewSubtitle = document.getElementById('view-subtitle');
    const themeToggle = document.getElementById('theme-toggle');
    const docCountBadge = document.getElementById('sidebar-doc-count');

    // Badges
    const badgeGemini = document.getElementById('badge-gemini');
    const badgeHf = document.getElementById('badge-hf');

    // Search view
    const searchForm = document.getElementById('search-form');
    const searchQuery = document.getElementById('search-query');
    const searchK = document.getElementById('search-k');
    const kValue = document.getElementById('k-value');
    const searchThreshold = document.getElementById('search-threshold');
    const thresholdValue = document.getElementById('threshold-value');
    const searchEmptyState = document.getElementById('search-empty-state');
    const searchResultsGrid = document.getElementById('search-results-grid');
    const searchLoader = document.getElementById('search-loader');

    // Insights view
    const insightsForm = document.getElementById('insights-form');
    const insightsQuery = document.getElementById('insights-query');
    const insightsProvider = document.getElementById('insights-provider');
    const insightsEmptyState = document.getElementById('insights-empty-state');
    const insightsLoader = document.getElementById('insights-loader');
    const insightsContentArea = document.getElementById('insights-content-area');
    const answerBody = document.getElementById('answer-body-markdown');
    const toggleAccordion = document.getElementById('toggle-accordion');
    const accordionContent = document.getElementById('accordion-content-body');
    const insightsBtn = document.getElementById('insights-btn');
    const insightsLoaderText = document.getElementById('insights-loader-text');

    // Documents view
    const fileDropzone = document.getElementById('file-dropzone');
    const fileInput = document.getElementById('file-input');
    const uploadFileInfo = document.getElementById('upload-file-info');
    const uploadFilename = document.getElementById('upload-filename');
    const uploadFilesize = document.getElementById('upload-filesize');
    const textIngestForm = document.getElementById('text-ingest-form');
    const textDocTitle = document.getElementById('text-doc-title');
    const textDocContent = document.getElementById('text-doc-content');
    const advancedToggle = document.getElementById('advanced-toggle');
    const advancedFields = document.getElementById('advanced-fields');
    const chunkMinSize = document.getElementById('chunk-size');
    const chunkOverlapSize = document.getElementById('chunk-overlap');
    const docsEmptyState = document.getElementById('docs-empty-state');
    const docsTable = document.getElementById('docs-table');
    const docsTableBody = document.getElementById('docs-table-body');
    const ingestBtn = document.getElementById('ingest-btn');

    // Settings view
    const settingsForm = document.getElementById('settings-form');
    const settingsGeminiKey = document.getElementById('settings-gemini-key');
    const settingsHfKey = document.getElementById('settings-hf-key');
    const envChromaPath = document.getElementById('env-chroma-path');
    const envEmbeddingModel = document.getElementById('env-embedding-model');
    const passwordVisibilityBtns = document.querySelectorAll('.btn-toggle-visibility');

    // Notifications
    const notificationsBox = document.getElementById('notifications-box');

    /* --- Notification helper --- */
    function showNotification(message, type = 'info') {
        const id = Date.now();
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.id = `notif-${id}`;
        
        let icon = '✦';
        if (type === 'success') icon = '✓';
        if (type === 'error') icon = '⚠';
        
        notification.innerHTML = `
            <span class="notification-icon">${icon}</span>
            <span class="notification-message">${message}</span>
        `;
        
        notificationsBox.appendChild(notification);
        
        // Remove after 4 seconds with fade out animation
        setTimeout(() => {
            notification.style.animation = 'notification-slide-out 0.3s cubic-bezier(0.25, 0.8, 0.25, 1) forwards';
            setTimeout(() => {
                notification.remove();
            }, 300);
        }, 4000);
    }

    /* --- Tab Routing --- */
    menuButtons.forEach(button => {
        button.addEventListener('click', () => {
            const targetTab = button.getAttribute('data-tab');
            
            // Update buttons
            menuButtons.forEach(btn => btn.classList.remove('active'));
            button.classList.add('active');
            
            // Update panels
            tabPanels.forEach(panel => panel.classList.remove('active'));
            const activePanel = document.getElementById(targetTab);
            activePanel.classList.add('active');
            
            // Update titles
            const title = button.querySelector('span').innerText;
            viewTitle.innerText = title;
            viewSubtitle.innerText = subtitles[targetTab];
            
            state.activeTab = targetTab;
        });
    });

    /* --- Password Visibility Toggle --- */
    passwordVisibilityBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const input = btn.previousElementSibling;
            if (input.type === 'password') {
                input.type = 'text';
                btn.style.color = 'hsl(var(--primary))';
            } else {
                input.type = 'password';
                btn.style.color = 'hsl(var(--text-dim))';
            }
        });
    });

    /* --- Advanced Settings Toggle (Ingestion) --- */
    advancedToggle.addEventListener('click', () => {
        advancedFields.classList.toggle('hidden');
        advancedToggle.querySelector('.accordion-arrow').classList.toggle('rotated');
    });

    /* --- Accordion References (Insights) --- */
    toggleAccordion.addEventListener('click', () => {
        toggleAccordion.classList.toggle('active');
        accordionContent.classList.toggle('hidden');
    });

    /* --- Theme Toggle --- */
    themeToggle.addEventListener('click', () => {
        document.body.classList.toggle('light-theme');
        document.body.classList.toggle('dark-theme');
        showNotification('Theme toggled successfully', 'info');
    });

    /* --- Value Sliders Sync --- */
    searchK.addEventListener('input', (e) => {
        kValue.innerText = e.target.value;
    });

    searchThreshold.addEventListener('input', (e) => {
        thresholdValue.innerText = parseFloat(e.target.value).toFixed(2);
    });

    /* --- Helper: Parse Markdown to HTML (Offline rendering) --- */
    function renderMarkdown(mdText) {
        if (!mdText) return '';
        
        let html = mdText;
        
        // Handle GitHub style alert blocks
        // e.g. > [!NOTE]\n> message
        const alertRegex = />\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*\n((?:>\s*.*\n?)+)/gi;
        html = html.replace(alertRegex, (match, type, content) => {
            const cleanContent = content.replace(/^>\s*/gm, '').trim();
            const alertClass = `alert-${type.toLowerCase()}`;
            return `<blockquote class="${alertClass}"><p><strong>${type}</strong>: ${cleanContent}</p></blockquote>`;
        });
        
        // Handle normal blockquotes
        html = html.replace(/^\>\s+(.*)$/gm, '<blockquote>$1</blockquote>');
        
        // Headings
        html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
        html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
        html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
        
        // Bold & Italic
        html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');
        
        // Lists
        // Group bullet points
        const listRegex = /(?:^\s*-\s+(.*)\n?)+/gm;
        html = html.replace(listRegex, (match) => {
            const items = match.trim().split('\n').map(item => {
                const cleanItem = item.replace(/^\s*-\s+/, '');
                return `<li>${cleanItem}</li>`;
            }).join('');
            return `<ul>${items}</ul>`;
        });
        
        // Line breaks (convert double newlines to paragraphs)
        html = html.split('\n\n').map(para => {
            para = para.trim();
            if (!para) return '';
            if (para.startsWith('<h') || para.startsWith('<ul') || para.startsWith('<block') || para.startsWith('<li')) {
                return para;
            }
            return `<p>${para}</p>`;
        }).join('\n');
        
        return html;
    }

    /* --- API Integrations --- */
    const API_BASE = '';

    // Fetch and sync system configuration status
    async function updateSystemStatus() {
        try {
            const res = await fetch(`${API_BASE}/api/status`);
            const data = await res.json();
            
            state.systemStatus = data;
            
            // Sync badges
            if (data.gemini_configured) {
                badgeGemini.classList.add('active');
            } else {
                badgeGemini.classList.remove('active');
            }
            
            if (data.huggingface_configured) {
                badgeHf.classList.add('active');
            } else {
                badgeHf.classList.remove('active');
            }
            
            // Sync settings inputs (if not already entered/focused)
            if (document.activeElement !== settingsGeminiKey && !settingsGeminiKey.value && data.gemini_configured) {
                settingsGeminiKey.value = '••••••••••••••••••••';
            }
            if (document.activeElement !== settingsHfKey && !settingsHfKey.value && data.huggingface_configured) {
                settingsHfKey.value = '••••••••••••••••••••';
            }
            
            // Sync settings info
            envChromaPath.innerText = data.chroma_dir;
            envChromaPath.title = data.chroma_dir;
            envEmbeddingModel.innerText = data.embedding_model;
            
        } catch (err) {
            console.error('Error fetching system status:', err);
            showNotification('Could not connect to FastAPI backend server.', 'error');
        }
    }

    // Fetch and list ingested documents
    async function loadDocuments() {
        try {
            const res = await fetch(`${API_BASE}/api/documents`);
            const data = await res.json();
            
            state.documents = data.documents || [];
            
            // Sync sidebar count
            docCountBadge.innerText = state.documents.length;
            
            // Populate table
            if (state.documents.length === 0) {
                docsEmptyState.classList.remove('hidden');
                docsTable.classList.add('hidden');
            } else {
                docsEmptyState.classList.add('hidden');
                docsTable.classList.remove('hidden');
                
                docsTableBody.innerHTML = '';
                state.documents.forEach(doc => {
                    const row = document.createElement('tr');
                    row.innerHTML = `
                        <td style="font-weight: 500; word-break: break-all;">${doc.filename}</td>
                        <td style="font-family: var(--font-mono); font-size:12px;">${doc.chunk_count}</td>
                        <td style="font-family: var(--font-mono); font-size:12px;">${doc.pages_count}</td>
                        <td class="doc-action-cell">
                            <button class="btn btn-danger btn-sm delete-doc-btn" data-filename="${doc.filename}">
                                Delete
                            </button>
                        </td>
                    `;
                    docsTableBody.appendChild(row);
                });
                
                // Add delete listeners
                document.querySelectorAll('.delete-doc-btn').forEach(btn => {
                    btn.addEventListener('click', async (e) => {
                        const filename = btn.getAttribute('data-filename');
                        if (confirm(`Are you sure you want to remove all embeddings for "${filename}"?`)) {
                            await deleteDoc(filename);
                        }
                    });
                });
            }
        } catch (err) {
            console.error('Error loading documents:', err);
        }
    }

    // Delete document
    async function deleteDoc(filename) {
        try {
            const res = await fetch(`${API_BASE}/api/documents/${encodeURIComponent(filename)}`, {
                method: 'DELETE'
            });
            const data = await res.json();
            showNotification(data.message, 'success');
            await loadDocuments();
            await updateSystemStatus();
        } catch (err) {
            console.error('Error deleting document:', err);
            showNotification(`Failed to delete document: ${err.message}`, 'error');
        }
    }

    /* --- Settings Form Submission --- */
    settingsForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const gemini_key = settingsGeminiKey.value === '••••••••••••••••••••' ? null : settingsGeminiKey.value;
        const hf_key = settingsHfKey.value === '••••••••••••••••••••' ? null : settingsHfKey.value;
        
        try {
            const payload = {};
            if (gemini_key !== null) payload.gemini_key = gemini_key;
            if (hf_key !== null) payload.hf_key = hf_key;
            
            const res = await fetch(`${API_BASE}/api/settings`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            
            const data = await res.json();
            showNotification(data.message, 'success');
            await updateSystemStatus();
            
            // clear inputs that were saved (except placeholder)
            if (gemini_key !== null && gemini_key) settingsGeminiKey.value = '••••••••••••••••••••';
            if (hf_key !== null && hf_key) settingsHfKey.value = '••••••••••••••••••••';
            
        } catch (err) {
            showNotification('Error updating settings: ' + err.message, 'error');
        }
    });

    /* --- File Upload Area handlers --- */
    fileDropzone.addEventListener('click', () => fileInput.click());

    fileDropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        fileDropzone.classList.add('dragover');
    });

    ['dragleave', 'dragend', 'drop'].forEach(eventName => {
        fileDropzone.addEventListener(eventName, () => {
            fileDropzone.classList.remove('dragover');
        });
    });

    fileDropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        if (e.dataTransfer.files.length > 0) {
            handleFileSelect(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            handleFileSelect(fileInput.files[0]);
        }
    });

    function handleFileSelect(file) {
        state.selectedFile = file;
        uploadFilename.innerText = file.name;
        
        // Format size
        let sizeText = file.size + ' B';
        if (file.size > 1024 * 1024) {
            sizeText = (file.size / (1024 * 1024)).toFixed(1) + ' MB';
        } else if (file.size > 1024) {
            sizeText = (file.size / 1024).toFixed(1) + ' KB';
        }
        uploadFilesize.innerText = sizeText;
        
        uploadFileInfo.classList.remove('hidden');
        
        // Auto ingest file
        uploadFile(file);
    }

    async function uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('chunk_size', parseInt(chunkMinSize.value));
        formData.append('chunk_overlap', parseInt(chunkOverlapSize.value));
        
        // Visual loading state
        fileDropzone.style.pointerEvents = 'none';
        fileDropzone.classList.add('dragover');
        const originalHTML = fileDropzone.innerHTML;
        fileDropzone.innerHTML = `
            <div class="spinner-aurora"></div>
            <h3>Indexing file contents...</h3>
            <p>Chunking text and loading vector embeddings.</p>
        `;
        
        try {
            const res = await fetch(`${API_BASE}/api/ingest-file`, {
                method: 'POST',
                body: formData
            });
            
            if (!res.ok) {
                const errData = await res.json();
                throw new Error(errData.detail || 'Failed to ingest file.');
            }
            
            const data = await res.json();
            showNotification(`Successfully indexed "${file.name}" into ${data.chunks_count} chunks.`, 'success');
            
            // Refresh documents
            await loadDocuments();
            
        } catch (err) {
            showNotification(err.message, 'error');
        } finally {
            // Restore dropzone
            fileDropzone.style.pointerEvents = 'auto';
            fileDropzone.classList.remove('dragover');
            fileDropzone.innerHTML = originalHTML;
            uploadFileInfo.classList.add('hidden');
            state.selectedFile = null;
        }
    }

    /* --- Text Ingestion Form Submission --- */
    textIngestForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const payload = {
            text: textDocContent.value,
            filename: textDocTitle.value.endsWith('.txt') ? textDocTitle.value : textDocTitle.value + '.txt',
            chunk_size: parseInt(chunkMinSize.value),
            chunk_overlap: parseInt(chunkOverlapSize.value)
        };
        
        // button loading state
        const originalText = ingestBtn.querySelector('span').innerText;
        ingestBtn.querySelector('span').innerText = 'Ingesting...';
        ingestBtn.disabled = true;
        ingestBtn.querySelector('.btn-loader').classList.remove('hidden');
        
        try {
            const res = await fetch(`${API_BASE}/api/ingest-text`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            
            if (!res.ok) {
                const errData = await res.json();
                throw new Error(errData.detail || 'Ingestion error.');
            }
            
            const data = await res.json();
            showNotification(`Successfully ingested text as "${data.filename}" (${data.chunks_count} chunks).`, 'success');
            
            // clear inputs
            textDocTitle.value = '';
            textDocContent.value = '';
            
            await loadDocuments();
            
        } catch (err) {
            showNotification(err.message, 'error');
        } finally {
            ingestBtn.querySelector('span').innerText = originalText;
            ingestBtn.disabled = false;
            ingestBtn.querySelector('.btn-loader').classList.add('hidden');
        }
    });

    /* --- Semantic Search Submit --- */
    searchForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const query = searchQuery.value.trim();
        if (!query) return;
        
        searchEmptyState.classList.add('hidden');
        searchLoader.classList.add('active');
        searchLoader.classList.remove('hidden');
        searchResultsGrid.innerHTML = '';
        
        try {
            const res = await fetch(`${API_BASE}/api/search`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query: query,
                    k: parseInt(searchK.value),
                    threshold: parseFloat(searchThreshold.value)
                })
            });
            
            const data = await res.json();
            const results = data.results || [];
            
            searchLoader.classList.add('hidden');
            searchLoader.classList.remove('active');
            
            if (results.length === 0) {
                searchResultsGrid.innerHTML = '';
                searchEmptyState.classList.remove('hidden');
                searchEmptyState.querySelector('h3').innerText = 'No Matches Found';
                searchEmptyState.querySelector('p').innerText = 'Try lowering the relevance threshold or searching for different keywords.';
                return;
            }
            
            // Render results
            results.forEach(result => {
                const score = result.score;
                let scoreClass = 'score-medium';
                if (score >= 0.6) scoreClass = 'score-high';
                
                // Highlight terms from query
                let highlightedText = result.text;
                const terms = query.toLowerCase().split(/\s+/).filter(t => t.length > 3);
                terms.forEach(term => {
                    // Escape regex special chars
                    const escapedTerm = term.replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&');
                    const regex = new RegExp(`(${escapedTerm})`, 'gi');
                    highlightedText = highlightedText.replace(regex, '<mark>$1</mark>');
                });
                
                const card = document.createElement('div');
                card.className = 'result-card';
                card.innerHTML = `
                    <div class="result-header">
                        <div class="result-meta-left">
                            <svg class="meta-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>
                            <span>Similarity Match</span>
                        </div>
                        <span class="score-badge ${scoreClass}">Score: ${score.toFixed(3)}</span>
                    </div>
                    <div class="result-text">${highlightedText}</div>
                    <div class="result-footer">
                        <span class="doc-source" title="${result.metadata.source}">${result.metadata.source}</span>
                        <span class="doc-page">Page ${result.metadata.page || 1}</span>
                    </div>
                `;
                searchResultsGrid.appendChild(card);
            });
            
        } catch (err) {
            searchLoader.classList.add('hidden');
            searchLoader.classList.remove('active');
            showNotification('Search failed: ' + err.message, 'error');
        }
    });

    /* --- Insights Generation Submit --- */
    insightsForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const query = insightsQuery.value.trim();
        if (!query) return;
        
        insightsEmptyState.classList.add('hidden');
        insightsContentArea.classList.add('hidden');
        insightsLoader.classList.remove('hidden');
        insightsLoaderText.innerText = 'Scanning vector database...';
        
        insightsBtn.disabled = true;
        insightsBtn.querySelector('span').innerText = 'Synthesizing...';
        insightsBtn.querySelector('.btn-loader').classList.remove('hidden');
        
        try {
            const provider = insightsProvider.value;
            
            insightsLoaderText.innerText = 'Synthesizing response from LLM context...';
            
            const res = await fetch(`${API_BASE}/api/insights`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query: query,
                    provider: provider,
                    k: parseInt(searchK.value),
                    threshold: parseFloat(searchThreshold.value)
                })
            });
            
            if (!res.ok) {
                const errData = await res.json();
                throw new Error(errData.detail || 'Failed to synthesize insights.');
            }
            
            const data = await res.json();
            
            insightsLoader.classList.add('hidden');
            insightsContentArea.classList.remove('hidden');
            
            // 1. Render Markdown Answer
            answerBody.innerHTML = renderMarkdown(data.answer);
            
            // 2. Populate retrieved accordion references
            const chunks = data.context_chunks || [];
            if (chunks.length === 0) {
                accordionContent.innerHTML = '<p style="color:var(--text-dim); font-size:12px;">No background contexts were returned.</p>';
            } else {
                accordionContent.innerHTML = '';
                chunks.forEach((chunk, index) => {
                    const item = document.createElement('div');
                    item.className = 'ref-chunk-item';
                    item.innerHTML = `
                        <div class="ref-chunk-meta">
                            <span>#${index + 1} - ${chunk.metadata.source} (Page ${chunk.metadata.page || 1})</span>
                            <span>Match score: ${chunk.score.toFixed(3)}</span>
                        </div>
                        <div class="ref-chunk-text">${chunk.text}</div>
                    `;
                    accordionContent.appendChild(item);
                });
            }
            
        } catch (err) {
            insightsLoader.classList.add('hidden');
            insightsEmptyState.classList.remove('hidden');
            showNotification('Insight generation failed: ' + err.message, 'error');
        } finally {
            insightsBtn.disabled = false;
            insightsBtn.querySelector('span').innerText = 'Synthesize Insights';
            insightsBtn.querySelector('.btn-loader').classList.add('hidden');
        }
    });

    // Initialize application data
    updateSystemStatus();
    loadDocuments();
});
