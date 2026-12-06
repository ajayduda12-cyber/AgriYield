// Assessment history script: fetch, display, filter, inspect, delete, and export records.
let allAssessments = [];


// Load assessments from Flask API

// Fetch all saved assessments and pass them to the table renderer.
async function loadAssessments() {
    const table = document.getElementById('assessmentTable');
    const message = document.getElementById('message');

    table.innerHTML = '<tr><td colspan="11">Loading...</td></tr>';
    message.textContent = '';

    try {
        const response = await fetch(apiUrl('/api/assessments'));
        const assessments = await readApiJson(response);

        if (!response.ok) {
            throw new Error(assessments.error || 'Failed to retrieve assessments.');
        }

        allAssessments = assessments;
        displayAssessments(allAssessments);

    } catch (error) {
        table.innerHTML = '<tr><td colspan="11">Unable to load assessments.</td></tr>';
        message.textContent = error.message;
    }
}


// Display assessments in the table

// Render each assessment row and attach view/delete actions.
function displayAssessments(assessments) {
    const table = document.getElementById('assessmentTable');
    const message = document.getElementById('message');

    table.innerHTML = '';
    message.textContent = '';

    if (assessments.length === 0) {
        table.innerHTML = '<tr><td colspan="11">No assessments found.</td></tr>';
        return;
    }

    assessments.forEach(a => {
        const row = document.createElement('tr');

        const values = [
            a.id,
            a.state,
            a.district,
            a.crop,
            a.yield_per_hectare,
            a.area,
            a.total_production,
            a.gross_revenue,
            a.financing_estimate,
            a.created_at
        ];

        values.forEach(value => {
            const cell = document.createElement('td');
            cell.textContent = value ?? '';
            row.appendChild(cell);
        });

        // Actions cell
        const actionCell = document.createElement('td');

        // View button
        const viewBtn = document.createElement('button');
        viewBtn.textContent = 'View';
        viewBtn.className = 'action-btn';

        viewBtn.onclick = function () {
            viewDetails(a.id);
        };

        // Delete button
        const deleteBtn = document.createElement('button');
        deleteBtn.textContent = 'Delete';
        deleteBtn.className = 'action-btn';

        deleteBtn.onclick = async function () {
            if (!confirm('Are you sure you want to delete this assessment?')) {
                return;
            }

            try {
                const deleteResponse = await fetch(
                    apiUrl(`/api/assessments/${a.id}`),
                    { method: 'DELETE' }
                );

                const result = await readApiJson(deleteResponse);

                if (!deleteResponse.ok) {
                    throw new Error(result.error || 'Delete failed.');
                }

                await 
// Populate the history table when the page first loads.
loadAssessments();

            } catch (error) {
                message.textContent = error.message;
            }
        };

        actionCell.appendChild(viewBtn);
        actionCell.appendChild(deleteBtn);

        row.appendChild(actionCell);
        table.appendChild(row);
    });
}


// Search and filter assessments

// Filter the loaded assessment list using the state/district/crop text inputs.
function filterAssessments() {
    const state = document.getElementById('searchState')
        .value.trim().toLowerCase();

    const district = document.getElementById('searchDistrict')
        .value.trim().toLowerCase();

    const crop = document.getElementById('searchCrop')
        .value.trim().toLowerCase();

    const filtered = allAssessments.filter(a => {
        return String(a.state ?? '').toLowerCase().includes(state) &&
               String(a.district ?? '').toLowerCase().includes(district) &&
               String(a.crop ?? '').toLowerCase().includes(crop);
    });

    displayAssessments(filtered);
}


// Reset filters

// Clear search fields and show the full cached assessment list again.
function resetFilters() {
    document.getElementById('searchState').value = '';
    document.getElementById('searchDistrict').value = '';
    document.getElementById('searchCrop').value = '';

    displayAssessments(allAssessments);
}


// View assessment details

// Fetch a record by ID and display its fields inside the details modal.
async function viewDetails(id) {
    const content = document.getElementById('detailsContent');
    const modal = document.getElementById('detailsModal');

    content.textContent = 'Loading details...';
    modal.style.display = 'block';

    try {
        const response = await fetch(apiUrl(`/api/assessments/${id}`));
        const assessment = await readApiJson(response);

        if (!response.ok) {
            throw new Error(assessment.error || 'Failed to load details.');
        }

        content.innerHTML = '';

        const details = [
            ['Assessment ID', assessment.id],
            ['State', assessment.state],
            ['District', assessment.district],
            ['Soil', assessment.soil],
            ['Crop', assessment.crop],
            ['Predicted Yield (kg/ha)', assessment.yield_per_hectare],
            ['Farm Area (ha)', assessment.area],
            ['Price per kg (₹)', assessment.price_per_kg],
            ['Total Production (kg)', assessment.total_production],
            ['Gross Revenue (₹)', assessment.gross_revenue],
            ['Financing Estimate (₹)', assessment.financing_estimate],
            ['Created At', assessment.created_at],
            ['Updated At', assessment.updated_at]
        ];

        details.forEach(([label, value]) => {
            const p = document.createElement('p');
            const strong = document.createElement('strong');

            strong.textContent = label + ': ';
            p.appendChild(strong);

            p.appendChild(document.createTextNode(value ?? ''));

            content.appendChild(p);
        });

    } catch (error) {
        content.textContent = error.message;
    }
}


// Close details modal

// Hide the details modal.
function closeDetails() {
    document.getElementById('detailsModal').style.display = 'none';
}


// Navigate to the backend CSV export endpoint.
function exportAssessments() {
    window.location.href = apiUrl("/api/assessments/export");
}

// Load records when the page opens

// Populate the history table when the page first loads.
loadAssessments();