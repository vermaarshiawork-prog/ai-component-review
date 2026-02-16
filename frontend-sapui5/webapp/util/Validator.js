sap.ui.define([], function () {
    "use strict";

    // AI-related keywords for relevance check
    var AI_KEYWORDS = [
        "model", "ml", "machine learning", "inference", "training", "nlp",
        "llm", "embeddings", "vector", "rag", "classification", "prediction",
        "generation", "prompt", "token", "transformer", "computer vision",
        "neural", "deep learning", "ai", "artificial intelligence", "gpt",
        "bert", "fine-tuning", "reinforcement", "chatbot", "generative"
    ];

    // Generic names that should be rejected
    var GENERIC_NAMES = ["tool", "package", "software", "library", "module", "component", "utility", "app", "application"];

    // Approved repository domains
    var APPROVED_DOMAINS = ["github.com", "gitlab.com", "bitbucket.org", "github.wdf.sap.corp"];

    // Binary file extensions to reject
    var BINARY_EXTENSIONS = [".exe", ".msi", ".zip", ".tar", ".tgz", ".tar.gz", ".jar", ".war", ".rar", ".7z", ".dmg", ".pkg", ".deb", ".rpm"];

    // Sensitive data keywords
    var SENSITIVE_KEYWORDS = ["personal", "confidential", "internal", "customer", "partner", "pii", "gdpr", "hipaa", "private"];

    return {

        /**
         * Check if value is non-empty after trimming
         * @param {string} value - The value to check
         * @returns {boolean} True if non-empty
         */
        isNonEmpty: function (value) {
            return typeof value === "string" && value.trim().length > 0;
        },

        /**
         * Validate FOSS name
         * @param {string} value - The FOSS name
         * @returns {object} { valid: boolean, error: string|null }
         */
        validateFossName: function (value) {
            if (!this.isNonEmpty(value)) {
                return { valid: false, error: "fossNameRequired" };
            }

            var trimmed = value.trim();

            // Length check: 3-80 characters
            if (trimmed.length < 3 || trimmed.length > 80) {
                return { valid: false, error: "fossNameLength" };
            }

            // Character validation: letters, digits, spaces, hyphens, underscores
            var validPattern = /^[a-zA-Z0-9\s\-_]+$/;
            if (!validPattern.test(trimmed)) {
                return { valid: false, error: "fossNameInvalid" };
            }

            // Reject generic names
            var lowerName = trimmed.toLowerCase();
            for (var i = 0; i < GENERIC_NAMES.length; i++) {
                if (lowerName === GENERIC_NAMES[i]) {
                    return { valid: false, error: "fossNameGeneric" };
                }
            }

            return { valid: true, error: null };
        },

        /**
         * Validate semantic version
         * @param {string} value - The version string
         * @returns {object} { valid: boolean, error: string|null, suggestion: string|null }
         */
        validateVersion: function (value) {
            if (!this.isNonEmpty(value)) {
                return { valid: false, error: "versionRequired", suggestion: null };
            }

            var trimmed = value.trim();

            // Full SemVer regex with optional pre-release and build metadata
            var semverRegex = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$/;

            if (semverRegex.test(trimmed)) {
                return { valid: true, error: null, suggestion: null };
            }

            // Generate suggestion for incomplete versions
            var suggestion = this._suggestVersion(trimmed);

            return { valid: false, error: "versionInvalid", suggestion: suggestion };
        },

        /**
         * Generate version suggestion
         * @private
         */
        _suggestVersion: function (value) {
            var trimmed = value.trim();
            
            // If just a number like "1", suggest "1.0.0"
            if (/^\d+$/.test(trimmed)) {
                return trimmed + ".0.0";
            }
            
            // If two numbers like "1.2", suggest "1.2.0"
            if (/^\d+\.\d+$/.test(trimmed)) {
                return trimmed + ".0";
            }

            return null;
        },

        /**
         * Validate repository URL
         * @param {string} value - The URL
         * @returns {object} { valid: boolean, error: string|null }
         */
        validateRepoUrl: function (value) {
            if (!this.isNonEmpty(value)) {
                return { valid: false, error: "repoUrlRequired" };
            }

            var trimmed = value.trim();

            // Must start with https://
            if (!trimmed.startsWith("https://")) {
                return { valid: false, error: "repoUrlHttps" };
            }

            // Check for binary file extensions
            var lowerUrl = trimmed.toLowerCase();
            for (var i = 0; i < BINARY_EXTENSIONS.length; i++) {
                if (lowerUrl.endsWith(BINARY_EXTENSIONS[i])) {
                    return { valid: false, error: "repoUrlBinary" };
                }
            }

            // Parse URL and check domain
            try {
                var url = new URL(trimmed);
                var hostname = url.hostname.toLowerCase();
                
                var isApprovedDomain = false;
                for (var j = 0; j < APPROVED_DOMAINS.length; j++) {
                    if (hostname === APPROVED_DOMAINS[j] || hostname.endsWith("." + APPROVED_DOMAINS[j])) {
                        isApprovedDomain = true;
                        break;
                    }
                }

                if (!isApprovedDomain) {
                    return { valid: false, error: "repoUrlDomain" };
                }

                // Check path depth (must have at least /org/repo)
                var pathParts = url.pathname.split("/").filter(function (p) {
                    return p.length > 0;
                });

                if (pathParts.length < 2) {
                    return { valid: false, error: "repoUrlPath" };
                }

            } catch (e) {
                return { valid: false, error: "repoUrlInvalid" };
            }

            return { valid: true, error: null };
        },

        /**
         * Validate business purpose
         * @param {string} value - The business purpose text
         * @returns {object} { valid: boolean, error: string|null }
         */
        validateBusinessPurpose: function (value) {
            if (!this.isNonEmpty(value)) {
                return { valid: false, error: "businessPurposeRequired" };
            }

            if (value.trim().length > 1000) {
                return { valid: false, error: "businessPurposeMaxLength" };
            }

            return { valid: true, error: null };
        },

        /**
         * Check for AI keywords in text
         * @param {string} text - The text to check
         * @returns {object} { hasKeywords: boolean, foundKeywords: string[] }
         */
        checkAIKeywords: function (text) {
            if (!text || typeof text !== "string") {
                return { hasKeywords: false, foundKeywords: [] };
            }

            var lowerText = text.toLowerCase();
            var foundKeywords = [];

            for (var i = 0; i < AI_KEYWORDS.length; i++) {
                if (lowerText.indexOf(AI_KEYWORDS[i]) !== -1) {
                    foundKeywords.push(AI_KEYWORDS[i]);
                }
            }

            return {
                hasKeywords: foundKeywords.length > 0,
                foundKeywords: foundKeywords
            };
        },

        /**
         * Check for sensitive data keywords in text
         * @param {string} text - The text to check
         * @returns {object} { hasKeywords: boolean, foundKeywords: string[] }
         */
        checkSensitiveKeywords: function (text) {
            if (!text || typeof text !== "string") {
                return { hasKeywords: false, foundKeywords: [] };
            }

            var lowerText = text.toLowerCase();
            var foundKeywords = [];

            for (var i = 0; i < SENSITIVE_KEYWORDS.length; i++) {
                if (lowerText.indexOf(SENSITIVE_KEYWORDS[i]) !== -1) {
                    foundKeywords.push(SENSITIVE_KEYWORDS[i]);
                }
            }

            return {
                hasKeywords: foundKeywords.length > 0,
                foundKeywords: foundKeywords
            };
        },

        /**
         * Validate Step 1: Component Identification
         * @param {object} data - Form data
         * @returns {boolean} True if step is valid
         */
        canProceedStep1: function (data) {
            var fossResult = this.validateFossName(data.fossName);
            var versionResult = this.validateVersion(data.version);
            var repoResult = this.validateRepoUrl(data.repoUrl);

            return fossResult.valid && versionResult.valid && repoResult.valid;
        },

        /**
         * Validate Step 2: Business Purpose & AI Relevance
         * @param {object} data - Form data
         * @returns {boolean} True if step is valid
         */
        canProceedStep2: function (data) {
            var purposeResult = this.validateBusinessPurpose(data.businessPurpose);
            
            if (!purposeResult.valid) {
                return false;
            }

            // AI selection is required
            if (data.usesAI === null) {
                return false;
            }

            // If AI=Yes, check for AI keywords
            if (data.usesAI === true) {
                var keywordResult = this.checkAIKeywords(data.businessPurpose);
                if (!keywordResult.hasKeywords) {
                    // Warning is shown but doesn't block if acknowledged
                    // For strict mode, return false here
                    return false;
                }
            }

            return true;
        },

        /**
         * Validate Step 3: Data Handling & Privacy
         * @param {object} data - Form data
         * @returns {boolean} True if step is valid
         */
        canProceedStep3: function (data) {
            // Data processing selection is required
            if (data.data.processing === null) {
                return false;
            }

            // If no data processing, step is valid
            if (data.data.processing === "no") {
                return true;
            }

            // If yes, need data movement selection
            if (!data.data.movement) {
                return false;
            }

            // Check sensitive types - at least one must be selected
            var types = data.data.sensitiveTypes;
            var hasSelection = types.pii || types.confidential || types.customer || types.partner || types.none;
            
            if (!hasSelection) {
                return false;
            }

            // If sensitive types selected (not "none"), details required
            var hasSensitiveType = types.pii || types.confidential || types.customer || types.partner;
            if (hasSensitiveType && !this.isNonEmpty(data.data.details)) {
                return false;
            }

            return true;
        },

        /**
         * Validate Step 4: Deployment Environment
         * @param {object} data - Form data
         * @returns {boolean} True if step is valid
         */
        canProceedStep4: function (data) {
            var deployment = data.deployment;
            return deployment.laptop || deployment.mobile || deployment.dataCenter || deployment.prodServer;
        },

        /**
         * Check if all steps are valid for submission
         * @param {object} data - Form data
         * @returns {boolean} True if form can be submitted
         */
        canSubmit: function (data) {
            return this.canProceedStep1(data) &&
                   this.canProceedStep2(data) &&
                   this.canProceedStep3(data) &&
                   this.canProceedStep4(data);
        },

        /**
         * Extensibility hook for async AI relevance validation
         * @param {string} text - The text to validate
         * @returns {Promise} Resolves to { relevant: boolean, reasons: string[] }
         */
        validateAIRelevanceAsync: function (text) {
            // Default implementation uses local keyword check
            // Can be overridden to call backend NLP service
            return new Promise(function (resolve) {
                var result = this.checkAIKeywords(text);
                resolve({
                    relevant: result.hasKeywords,
                    reasons: result.foundKeywords
                });
            }.bind(this));
        }
    };
});
