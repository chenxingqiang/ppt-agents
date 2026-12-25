/**
 * Claude Code Ready Kit — preflight checks before pointing Claude Code at the gateway.
 */

const path = require('path');
const fs = require('fs');
const DynamicConfigManager = require('./config/dynamic-config-manager');

const KIT_VERSION = '1.0.0';

function maskSecret(value) {
  if (!value || typeof value !== 'string') {
    return null;
  }
  if (value.length <= 8) {
    return '***';
  }
  return `${value.slice(0, 4)}…${value.slice(-4)}`;
}

function summarizeCatalog(config) {
  if (!config || !config.providers) {
    return { total_providers: 0, total_models: 0, model_source: 'none' };
  }
  let totalModels = 0;
  for (const entry of Object.values(config.providers)) {
    totalModels += (entry.models || []).length;
  }
  return {
    total_providers: Object.keys(config.providers).length,
    total_models: totalModels,
    model_source: config.model_source || 'static',
    generated_at: config.generated_at || null,
  };
}

function pushCheck(report, id, ok, message, extra = {}) {
  const entry = { id, ok, message, ...extra };
  report.checks.push(entry);
  return entry;
}

/**
 * @param {object} options
 * @param {string} [options.projectRoot] Repo root for .env lookup
 * @param {string} [options.host]
 * @param {number} [options.port]
 * @param {boolean} [options.ensureCatalog] Run discoverProviders if catalog missing/stale
 * @param {string} [options.baseUrl] When set, probe /health on a running gateway
 * @param {typeof fetch} [options.fetchImpl]
 */
async function runReadyChecks(options = {}) {
  const projectRoot = options.projectRoot || process.cwd();
  const host = options.host || process.env.GATEWAY_HOST || '127.0.0.1';
  const port = Number(options.port || process.env.GATEWAY_PORT || 8765);
  const baseUrl = (options.baseUrl || `http://${host}:${port}`).replace(/\/$/, '');

  const report = {
    kit_version: KIT_VERSION,
    generated_at: new Date().toISOString(),
    gateway: { host, port, base_url: baseUrl },
    ready: false,
    checks: [],
    catalog: null,
    claude_code: {
      anthropic_base_url: baseUrl,
      env_export: `export ANTHROPIC_BASE_URL=${baseUrl}`,
      notes: [],
    },
  };

  const envPath = path.join(projectRoot, '.env');
  if (fs.existsSync(envPath)) {
    require('dotenv').config({ path: envPath });
  }

  const openRouterKey = process.env.OPENROUTER_API_KEY || '';
  if (fs.existsSync(envPath)) {
    pushCheck(report, 'env_file', true, `Found .env at ${envPath}`);
  } else if (openRouterKey.trim()) {
    pushCheck(report, 'env_file', true, 'No .env file; OPENROUTER_API_KEY loaded from environment');
  } else {
    pushCheck(report, 'env_file', false, 'No .env in current directory and OPENROUTER_API_KEY not set');
  }
  if (openRouterKey.trim()) {
    pushCheck(report, 'openrouter_api_key', true, 'OPENROUTER_API_KEY is set', {
      masked: maskSecret(openRouterKey),
    });
  } else {
    pushCheck(report, 'openrouter_api_key', false, 'OPENROUTER_API_KEY is missing');
  }

  const gatewayApiKey = process.env.GATEWAY_API_KEY || '';
  if (gatewayApiKey.trim()) {
    report.claude_code.notes.push(
      'Gateway requires GATEWAY_API_KEY: set ANTHROPIC_AUTH_TOKEN to the same value when using Claude Code.'
    );
    report.claude_code.env_auth = 'export ANTHROPIC_AUTH_TOKEN=<your GATEWAY_API_KEY>';
  }

  const configManager = new DynamicConfigManager(
    options.configManagerOptions || {}
  );

  let config = await configManager.loadConfig();
  const needsCatalog =
    options.ensureCatalog !== false
    && (!config || (await configManager.shouldUpdateConfig()));

  if (needsCatalog) {
    await configManager.discoverProviders();
    config = await configManager.loadConfig();
  }

  const summary = summarizeCatalog(config);
  report.catalog = summary;
  if (summary.total_models > 0) {
    pushCheck(report, 'model_catalog', true, `Model catalog ready (${summary.total_models} models, source=${summary.model_source})`, summary);
  } else {
    pushCheck(report, 'model_catalog', false, 'Model catalog empty — run `claude-llm-gateway models sync`');
  }

  const syncInfo = configManager.getLastSyncInfo ? configManager.getLastSyncInfo() : null;
  if (syncInfo && syncInfo.source === 'static' && !openRouterKey.trim()) {
    pushCheck(report, 'openrouter_sync', false, 'Static catalog only; OpenRouter sync needs OPENROUTER_API_KEY');
  } else if (syncInfo && syncInfo.ok) {
    pushCheck(report, 'openrouter_sync', true, `OpenRouter sync ok (${syncInfo.total_models} models)`, { sync: syncInfo });
  } else if (summary.total_models > 0) {
    pushCheck(report, 'openrouter_sync', true, 'Using static/fallback catalog (offline or sync skipped)', { sync: syncInfo || {} });
  } else {
    pushCheck(report, 'openrouter_sync', false, 'No model catalog available for sync status');
  }

  if (options.baseUrl || options.probeHealth) {
    const fetchImpl = options.fetchImpl || require('node-fetch');
    try {
      const res = await fetchImpl(`${baseUrl}/health`, { headers: { Connection: 'close' } });
      if (res.ok) {
        const body = await res.json();
        pushCheck(report, 'gateway_health', true, 'Gateway /health OK', { status: body.status || 'ok' });
      } else {
        pushCheck(report, 'gateway_health', false, `Gateway /health returned ${res.status}`);
      }
    } catch (err) {
      pushCheck(report, 'gateway_health', false, `Gateway not reachable at ${baseUrl} (${err.message})`);
    }
  }

  report.ready = report.checks.every((c) => c.ok);
  report.quality_score = report.checks.filter((c) => c.ok).length;
  return report;
}

module.exports = {
  KIT_VERSION,
  maskSecret,
  summarizeCatalog,
  runReadyChecks,
};