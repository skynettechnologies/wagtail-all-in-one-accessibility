/**
 * ---------------------------------------------------------------------------
 * app.js - loads the widget settings and starts the page
 * ---------------------------------------------------------------------------
 * Loaded last. The website is the domain the Wagtail admin sent (boot data),
 * otherwise this page's own hostname (window.location.hostname).
 *
 * 1. The server route (action fetchWidgetSettings) loads its settings. It never
 *    registers anything.
 * 2. A website that is not registered yet answers {"not_registered": true}. Only then
 *    the page registers the free widget (action registerDomain -> add-user-domain).
 *    The server decides no_required_eu itself (ipapi.co is called by the server, never
 *    by the browser, so there is no CORS request):
 *      no_required_eu  0 = EU (ipapi.co in_eu: true)
 *                      1 = not EU (in_eu: false, or ipapi.co did not answer)
 *      name            admin name, or the website
 *      email           admin email, or no-reply@<website>
 * 3. Then the settings are shown.
 *
 * registerDomain is requested at most once per page. After a
 * website has been sent for registration, the page does not send it again for
 * 10 minutes, not on "Try again" and not after a reload (localStorage
 * "aioa-registered:<website>"); it only loads the settings again.
 */
(function (AIOA, window) {
  'use strict';

  const { $ } = AIOA.util;
  const state = AIOA.state;

  const REGISTERED_KEY = 'aioa-registered:';
  const REGISTER_AGAIN_AFTER = 10 * 60 * 1000; // ms: no second registration of a website before this

  let registerSent = false; // registerDomain was requested on this page

  /** Show the error view; Try again only helps when there is a website to load */
  function showError(message, title) {
    $('#error-title').textContent = title || 'We couldn\'t load your widget settings';
    $('#error-message').textContent = message;
    $('#retry-btn').hidden = !state.activeDomain;
    AIOA.ui.setView('error_block');
  }

  /** Route answer -> result, or an error (err.pending: the website is still being set up) */
  function checkResult(result) {
    if (!result || typeof result !== 'object') {
      throw new Error('Unexpected response from the server.');
    }
    if (result.error) {
      const err = new Error(result.error);
      err.pending = result.pending === true;
      throw err;
    }
    return result;
  }

  /** Load state.activeDomain, registering it first when it is not registered yet */
  function loadSettings() {
    if (!state.activeDomain) {
      showError('No valid website domain was found. Open the Wagtail admin on your website domain or on localhost (not an IP address), or set AIOA_DOMAIN in your Django settings.',
        'A valid domain is required');
      return;
    }

    AIOA.ui.setView('load');

    AIOA.api.route('fetchWidgetSettings', { url: state.activeDomain })
      .then(checkResult)
      .then((result) => (result.not_registered ? registerWebsite() : result))
      .then(applyResult)
      .catch((err) => {
        console.error('Error:', err);
        if (err.pending) {
          showError(err.message, 'Your widget is being set up');
        } else {
          showError(err instanceof TypeError ? 'Please check your connection and try again.' : (err.message || 'Please try again.'));
        }
      });
  }

  /* ---------- Registration (at most once) ---------- */

  function registeredRecently() {
    const sentAt = Number(AIOA.storage.get(REGISTERED_KEY + state.activeDomain)) || 0;
    return sentAt > 0 && Date.now() - sentAt < REGISTER_AGAIN_AFTER;
  }

  /** Register the free widget for state.activeDomain and resolve with its settings */
  function registerWebsite() {
    if (registerSent || registeredRecently()) {
      const err = new Error('Your website was just registered, and its settings are not ready yet. Please try again in a moment.');
      err.pending = true;
      return Promise.reject(err);
    }
    registerSent = true;
    AIOA.storage.set(REGISTERED_KEY + state.activeDomain, String(Date.now()));

    return AIOA.api.route('registerDomain', {
      url: state.activeDomain,
      username: AIOA.boot.name,
      email: AIOA.boot.email
    })
      .then(checkResult);
  }

  /* ---------- Settings ---------- */

  /** Show the saved settings, the plan (notice, tab order and locks) and the site line */
  function applyResult(result) {
    AIOA.storage.remove(REGISTERED_KEY + state.activeDomain); // registered: nothing left to wait for

    state.customPosition = Number(result.is_widget_custom_position) === 1 ? 1 : 0;
    state.customSize = Number(result.is_widget_custom_size) === 1 ? 1 : 0;

    AIOA.form.fill(AIOA.form.settingsFrom(result));
    AIOA.paid.fill(result);
    AIOA.plan.render(result.is_free_widget);
    AIOA.form.setDirty(false);
    AIOA.ui.setView('settings_block');

    // Paid plan: load the Dashboard link now, so the button opens it without waiting
    if (state.isPaid) {
      AIOA.dashboard.load();
    }
  }

  $('#retry-btn').addEventListener('click', loadSettings);

  /* ---------- Start ---------- */

  loadSettings();
})(window.AIOA, window);
