/**
 * Google Apps Script Error Handler Template
 * 
 * Wrap your main function logic in this template to automatically
 * report errors to the n8n self-healing webhook.
 * 
 * Usage:
 *   1. Copy this pattern into your Google Apps Script project
 *   2. Replace YOUR_WEBHOOK_URL with your n8n webhook endpoint
 *   3. Replace "YourScriptName" with the actual script name
 */

const N8N_ERROR_WEBHOOK = "https://isomer.app.n8n.cloud/webhook/gas-error-handler";

/**
 * Wraps any function with error handling that reports to n8n.
 * @param {Function} fn - The function to wrap
 * @param {string} scriptName - Name of the script for error reporting
 * @returns {*} The return value of fn, or undefined on error
 */
function withErrorReporting(fn, scriptName) {
  try {
    return fn();
  } catch (error) {
    const payload = {
      source: "Google Apps Script",
      scriptName: scriptName,
      errorMessage: error.message,
      stackTrace: error.stack,
      timestamp: new Date().toISOString(),
      scriptId: ScriptApp.getScriptId(),
      activeUser: Session.getActiveUser().getEmail()
    };

    try {
      UrlFetchApp.fetch(N8N_ERROR_WEBHOOK, {
        method: "post",
        contentType: "application/json",
        payload: JSON.stringify(payload),
        muteHttpExceptions: true
      });
    } catch (webhookError) {
      Logger.log("Failed to report error to n8n: " + webhookError.message);
    }

    // Re-throw so the script still fails visibly
    throw error;
  }
}

// ============================================================
// EXAMPLE USAGE
// ============================================================

function mainFunction() {
  withErrorReporting(function() {
    // Your automation logic here
    // e.g., SpreadsheetApp.getActiveSpreadsheet()...
  }, "LeadSync");
}

function onEdit(e) {
  withErrorReporting(function() {
    // Your onEdit trigger logic here
  }, "LeadSync-onEdit");
}
