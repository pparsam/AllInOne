/**
 * Web Element Scanner JavaScript
 * Handles scan progress updates, chart generation, and interactive UI elements
 */

// Handle real-time scan progress updates
function trackScanProgress(scanId) {
    const progressBar = document.getElementById('scanProgressBar');
    const statusText = document.getElementById('scanStatusText');
    const progressSection = document.getElementById('scanProgressSection');
    
    if (!progressBar || !progressSection) return;
    
    // Show progress section
    progressSection.style.display = 'block';
    
    // Set initial values
    progressBar.style.width = '5%';
    progressBar.textContent = '5%';
    progressBar.setAttribute('aria-valuenow', 5);
    statusText.textContent = 'Initializing scanner...';
    
    // Poll for progress updates
    const progressInterval = setInterval(() => {
        fetch(`/scan/progress/${scanId}`)
            .then(response => response.json())
            .then(data => {
                // Update progress bar
                const progress = data.progress || 0;
                progressBar.style.width = `${progress}%`;
                progressBar.textContent = `${progress}%`;
                progressBar.setAttribute('aria-valuenow', progress);
                
                // Update status text based on progress
                if (progress < 10) {
                    statusText.textContent = 'Initializing scanner...';
                } else if (progress < 30) {
                    statusText.textContent = 'Setting up browser...';
                } else if (progress < 50) {
                    statusText.textContent = 'Loading webpage...';
                } else if (progress < 60) {
                    statusText.textContent = 'Taking screenshot...';
                } else if (progress < 100) {
                    statusText.textContent = `Scanning elements: ${data.elements_found || 0} found...`;
                } else {
                    statusText.textContent = `Scan complete! Found ${data.elements_found || 0} elements.`;
                    clearInterval(progressInterval);
                    
                    // Reload the page after 2 seconds to show results
                    setTimeout(() => {
                        window.location.reload();
                    }, 2000);
                }
                
                // If scan is complete, stop polling
                if (data.status === 'completed' || progress >= 100) {
                    clearInterval(progressInterval);
                }
            })
            .catch(error => {
                console.error('Error fetching scan progress:', error);
            });
    }, 1000); // Poll every second
    
    // Stop polling after 2 minutes maximum
    setTimeout(() => {
        clearInterval(progressInterval);
    }, 120000);
}

// Generate element type distribution chart
function generateElementTypeChart(elementTypes, containerId) {
    const container = document.getElementById(containerId);
    if (!container || !elementTypes) return;
    
    const labels = Object.keys(elementTypes);
    const values = Object.keys(elementTypes).map(key => elementTypes[key]);
    
    Plotly.newPlot(containerId, [{
        x: labels,
        y: values,
        type: 'bar',
        marker: {
            color: 'rgba(0, 123, 255, 0.7)'
        }
    }], {
        title: 'Element Type Distribution',
        xaxis: {
            title: 'Element Type'
        },
        yaxis: {
            title: 'Count'
        }
    });
}

// Generate comparison chart
function generateComparisonChart(chartData, containerId) {
    const container = document.getElementById(containerId);
    if (!container || !chartData) return;
    
    // Create color array based on what each value represents
    const colors = [
        'rgba(40, 167, 69, 0.7)',  // Added - green
        'rgba(220, 53, 69, 0.7)',  // Removed - red
        'rgba(255, 193, 7, 0.7)',  // Modified - yellow
        'rgba(108, 117, 125, 0.7)' // Unchanged - gray
    ];
    
    Plotly.newPlot(containerId, [{
        x: chartData.labels,
        y: chartData.values,
        type: 'bar',
        marker: {
            color: colors
        }
    }], {
        title: 'Element Changes Summary',
        xaxis: {
            title: 'Change Type'
        },
        yaxis: {
            title: 'Count'
        }
    });
}

// Generate element type changes chart for comparison
function generateElementTypeChangesChart(elementTypes, containerId) {
    const container = document.getElementById(containerId);
    if (!container || !elementTypes) return;
    
    const elementTypeNames = Object.keys(elementTypes);
    
    const traces = [
        {
            x: elementTypeNames,
            y: elementTypeNames.map(type => elementTypes[type].added),
            name: 'Added',
            type: 'bar',
            marker: {color: 'rgba(40, 167, 69, 0.7)'}
        },
        {
            x: elementTypeNames,
            y: elementTypeNames.map(type => elementTypes[type].removed),
            name: 'Removed',
            type: 'bar',
            marker: {color: 'rgba(220, 53, 69, 0.7)'}
        },
        {
            x: elementTypeNames,
            y: elementTypeNames.map(type => elementTypes[type].modified),
            name: 'Modified',
            type: 'bar',
            marker: {color: 'rgba(255, 193, 7, 0.7)'}
        }
    ];
    
    Plotly.newPlot(containerId, traces, {
        title: 'Changes by Element Type',
        barmode: 'group',
        xaxis: {
            title: 'Element Type'
        },
        yaxis: {
            title: 'Count'
        }
    });
}

// Show element details in a modal
function showElementDetails(elementId, scanId) {
    // Implementation would depend on your modal structure
    // This is a placeholder for future implementation
    console.log(`Show details for element ${elementId} in scan ${scanId}`);
}

// Initialize scan form submission handler
function initScanFormHandler() {
    const scanForm = document.getElementById('scanForm');
    if (!scanForm) return;
    
    scanForm.addEventListener('submit', function(event) {
        // Don't prevent default form submission - we want the form to submit normally
        // But we'll store the scan name to use for tracking progress
        const scanName = document.getElementById('scan_name').value;
        localStorage.setItem('lastScanName', scanName);
        localStorage.setItem('scanInProgress', 'true');
        
        // Show the progress section
        const progressSection = document.getElementById('scanProgressSection');
        if (progressSection) {
            progressSection.style.display = 'block';
        }
    });
}

// Check if we need to show scan progress when page loads
function checkForActiveScan() {
    if (localStorage.getItem('scanInProgress') === 'true') {
        // Get the latest scan ID for this webpage
        const webpageId = window.location.pathname.split('/').pop();
        
        fetch(`/api/latest-scan/${webpageId}`)
            .then(response => response.json())
            .then(data => {
                if (data.scan_id) {
                    // Start tracking progress for this scan
                    trackScanProgress(data.scan_id);
                    // Clear the flag once we've started tracking
                    localStorage.removeItem('scanInProgress');
                }
            })
            .catch(error => {
                console.error('Error fetching latest scan:', error);
                localStorage.removeItem('scanInProgress');
            });
    }
}

// Initialize tooltips and popovers
document.addEventListener('DOMContentLoaded', function() {
    // Initialize scan form handler
    initScanFormHandler();
    
    // Check for active scan
    checkForActiveScan();
    
    // Initialize Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Initialize Bootstrap popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function(popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Initialize any scan progress bars on the page
    const scanProgressElement = document.getElementById('scan-progress');
    if (scanProgressElement) {
        const scanId = scanProgressElement.getAttribute('data-scan-id');
        if (scanId) {
            updateScanProgress(scanId);
        }
    }
    
    // Initialize any element charts on the page
    const elementChartContainer = document.getElementById('element-type-chart');
    if (elementChartContainer) {
        const elementTypesData = elementChartContainer.getAttribute('data-element-types');
        if (elementTypesData) {
            try {
                const elementTypes = JSON.parse(elementTypesData);
                generateElementTypeChart(elementTypes, 'element-type-chart');
            } catch (e) {
                console.error('Error parsing element types data:', e);
            }
        }
    }
    
    // Initialize any comparison charts on the page
    const comparisonChartContainer = document.getElementById('comparison-chart');
    if (comparisonChartContainer) {
        const chartData = comparisonChartContainer.getAttribute('data-chart-data');
        if (chartData) {
            try {
                const parsedChartData = JSON.parse(chartData);
                generateComparisonChart(parsedChartData, 'comparison-chart');
            } catch (e) {
                console.error('Error parsing comparison chart data:', e);
            }
        }
        
        // Also initialize element type changes chart if data exists
        const elementTypeChangesContainer = document.getElementById('element-type-changes-chart');
        if (elementTypeChangesContainer) {
            const elementTypesData = elementTypeChangesContainer.getAttribute('data-element-types');
            if (elementTypesData) {
                try {
                    const elementTypes = JSON.parse(elementTypesData);
                    generateElementTypeChangesChart(elementTypes, 'element-type-changes-chart');
                } catch (e) {
                    console.error('Error parsing element type changes data:', e);
                }
            }
        }
    }
});
