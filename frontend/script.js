
// Helper: retrieve a page element by its ID.
const $ = (id) => document.getElementById(id);
// Stores the historical inputs returned by autofill and the current predicted yield.
let autoData = {};
let predictedYield = 0;

// Populate a dropdown with a placeholder and the supplied option values.
function fillSelect(id, values, firstText) {
  const select = $(id);
  select.innerHTML = `<option value="">${firstText}</option>`;
  values.forEach(value => {
    const option = document.createElement('option');
    option.value = value;
    option.textContent = value;
    select.appendChild(option);
  });
}

// Fetch the available state/district/soil/crop options from the backend.
async function loadOptions(state = '') {
  const url = apiUrl(state ? `/api/options?state=${encodeURIComponent(state)}` : '/api/options');
  const response = await fetch(url);
  const data = await readApiJson(response);
  fillSelect('state', data.states, 'Select state');
  if (state) $('state').value = state;
  fillSelect('district', data.districts, 'Select district');
  fillSelect('soil', data.soil_types, 'Select soil');
  fillSelect('crop', data.crops, 'Select crop');
}

// When the state changes, refresh the district list for that state.
$('state').addEventListener('change', async () => {
  const response = await fetch(apiUrl(`/api/options?state=${encodeURIComponent($('state').value)}`));
  const data = await readApiJson(response);
  fillSelect('district', data.districts, 'Select district');
});

// On Predict yield, autofill numeric historical data while using the season selected by the user.
$('estimate').addEventListener('click', async () => {
  $('message').textContent = '';
  $('resultPanel').classList.add('hidden');
  predictedYield = 0;

  if (!$('state').value || !$('district').value || !$('soil').value || !$('crop').value || !$('season').value) {
    $('message').textContent = 'Please select state, district, soil type, crop, and season.';
    return;
  }

  const button = $('estimate');
  button.disabled = true;
  button.textContent = 'Predicting...';

  try {
    const autoResponse = await fetch(apiUrl('/api/autofill'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        state: $('state').value,
        district: $('district').value,
        soil_type: $('soil').value,
        crop: $('crop').value,
        season: $('season').value
      })
    });
    autoData = await readApiJson(autoResponse);
    if (!autoResponse.ok) throw new Error(autoData.error || 'Could not estimate agricultural inputs.');

    const predictionResponse = await fetch(apiUrl('/api/predict'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(autoData)
    });
    const result = await readApiJson(predictionResponse);
    if (!predictionResponse.ok) throw new Error(result.error || 'Prediction failed.');

    predictedYield = Number(result.predicted_yield);
    $('yieldResult').textContent = `${predictedYield.toLocaleString()} kg/hectare`;
    $('productionResult').textContent = '—';
    $('revenueResult').textContent = '—';
    $('loanResult').textContent = '—';
    $('area').value = '';
    $('price').value = '';
    $('resultPanel').classList.remove('hidden');
    $('resultPanel').scrollIntoView({ behavior: 'smooth' });
  } catch (error) {
    $('message').textContent = error.message;
  } finally {
    button.disabled = false;
    button.textContent = 'Predict yield';
  }
});

// Calculate production/revenue/illustrative financing and save the assessment.
$('calculateFinance').addEventListener('click', async () => {
  $('message').textContent = '';

  const area = Number($('area').value);
  const price = Number($('price').value);

  if (predictedYield <= 0) {
    $('message').textContent = 'Please predict crop yield first.';
    return;
  }

  if (area <= 0 || price <= 0 || !Number.isFinite(area) || !Number.isFinite(price)) {
    $('message').textContent = 'Please enter a valid farm area and selling price greater than zero.';
    return;
  }

  const production = predictedYield * area;
  const revenue = production * price;
  const loanAmount = revenue * 0.30;

  $('productionResult').textContent = `${production.toLocaleString(undefined, { maximumFractionDigits: 2 })} kg`;
  $('revenueResult').textContent = `₹${revenue.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;
  $('loanResult').textContent = `₹${loanAmount.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;

  const data = {
    state: $('state').value,
    district: $('district').value,
    soil: $('soil').value,
    crop: $('crop').value,

    yield_per_hectare: predictedYield,
    area: area,
    price_per_kg: price,

    total_production: production,
    gross_revenue: revenue,
    financing_estimate: loanAmount
  };

  try {
    const response = await fetch(apiUrl('/api/save_assessment'), {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(data)
    });

    const result = await readApiJson(response);

    if (response.ok) {
      $('message').textContent = `Assessment saved successfully! ID: ${result.assessment_id}`;
    } else {
      $('message').textContent = result.error || 'Calculation completed, but saving failed.';
    }

  } catch (error) {
    $('message').textContent = 'Calculation completed, but database connection failed.';
  }
});

loadOptions().catch(error => $('message').textContent = 'Unable to load options. ' + error.message);

// Reset the form/results so a fresh assessment can be started without reloading.
$('newAssessment').addEventListener('click', () => {
  $('state').value = '';
  fillSelect('district', [], 'Select district');
  $('soil').value = '';
  $('crop').value = '';
  $('season').value = '';
  $('area').value = '';
  $('price').value = '';
  $('yieldResult').textContent = '—';
  $('productionResult').textContent = '—';
  $('revenueResult').textContent = '—';
  $('loanResult').textContent = '—';
  $('resultPanel').classList.add('hidden');
  $('message').textContent = '';
  predictedYield = 0;
  autoData = {};
  $('estimate').textContent = 'Predict yield';
  $('estimate').disabled = false;
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

// Load dropdown options once when the page opens.
