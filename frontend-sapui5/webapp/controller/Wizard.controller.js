sap.ui.define([
    "sap/ui/core/mvc/Controller",
    "sap/ui/core/Fragment",
    "sap/m/MessageBox",
    "sap/m/MessageToast",
    "ai/review/util/Validator"
], function (Controller, Fragment, MessageBox, MessageToast, Validator) {
    "use strict";

    return Controller.extend("ai.review.controller.Wizard", {

        /**
         * Controller initialization
         */
        onInit: function () {
            this._oObjectPage = this.byId("objectPageLayout");
            this._oModel = this.getOwnerComponent().getModel();
            this._oResourceBundle = this.getOwnerComponent().getModel("i18n").getResourceBundle();
            
            // Initial validation
            this._validateStep1();
            this._validateStep2();
            this._validateStep3();
            this._validateStep4();
        },

        // ==========================================
        // INFO ICON HANDLERS
        // ==========================================

        /**
         * Handle info icon press (for mobile - show popover)
         */
        onInfoIconPress: function (oEvent) {
            var oIcon = oEvent.getSource();
            var sTooltip = oIcon.getTooltip();

            if (!this._oInfoPopover) {
                this._oInfoPopover = this.byId("infoPopover");
            }

            this.byId("infoPopoverText").setText(sTooltip);
            this._oInfoPopover.openBy(oIcon);
        },

        // ==========================================
        // STEP 1: COMPONENT IDENTIFICATION
        // ==========================================

        /**
         * FOSS Name live change handler
         */
        onFossNameChange: function (oEvent) {
            var sValue = oEvent.getParameter("value");
            this._oModel.setProperty("/fossName", sValue);
            
            var oResult = Validator.validateFossName(sValue);
            
            if (oResult.valid) {
                this._oModel.setProperty("/validation/fossNameState", "None");
                this._oModel.setProperty("/validation/fossNameStateText", "");
            } else {
                this._oModel.setProperty("/validation/fossNameState", "Error");
                this._oModel.setProperty("/validation/fossNameStateText", 
                    this._oResourceBundle.getText(oResult.error));
            }
            
            this._validateStep1();
        },

        /**
         * Version live change handler with auto-suggestion
         */
        onVersionChange: function (oEvent) {
            var sValue = oEvent.getParameter("value");
            this._oModel.setProperty("/version", sValue);
            
            var oResult = Validator.validateVersion(sValue);
            
            if (oResult.valid) {
                this._oModel.setProperty("/validation/versionState", "None");
                this._oModel.setProperty("/validation/versionStateText", "");
                this._oModel.setProperty("/ui/versionSuggestion", "");
            } else {
                this._oModel.setProperty("/validation/versionState", "Error");
                this._oModel.setProperty("/validation/versionStateText", 
                    this._oResourceBundle.getText(oResult.error));
                
                // Show suggestion if available
                if (oResult.suggestion) {
                    this._oModel.setProperty("/ui/versionSuggestion", 
                        this._oResourceBundle.getText("versionSuggestion", [oResult.suggestion]));
                } else {
                    this._oModel.setProperty("/ui/versionSuggestion", "");
                }
            }
            
            this._validateStep1();
        },

        /**
         * Repository URL live change handler
         */
        onRepoUrlChange: function (oEvent) {
            var sValue = oEvent.getParameter("value");
            this._oModel.setProperty("/repoUrl", sValue);
            
            var oResult = Validator.validateRepoUrl(sValue);
            
            if (oResult.valid) {
                this._oModel.setProperty("/validation/repoUrlState", "None");
                this._oModel.setProperty("/validation/repoUrlStateText", "");
                
                // Optional: Check if repo is reachable (would require backend service)
                // this._checkRepoReachability(sValue);
            } else {
                this._oModel.setProperty("/validation/repoUrlState", "Error");
                this._oModel.setProperty("/validation/repoUrlStateText", 
                    this._oResourceBundle.getText(oResult.error));
                this._oModel.setProperty("/repoReachable", null);
            }
            
            this._validateStep1();
        },

        /**
         * Validate Step 1 and update model
         */
        _validateStep1: function () {
            var oData = this._oModel.getData();
            var bValid = Validator.canProceedStep1(oData);
            this._oModel.setProperty("/validation/step1Valid", bValid);
        },

        // ==========================================
        // STEP 2: BUSINESS PURPOSE & AI RELEVANCE
        // ==========================================

        /**
         * Business Purpose live change handler
         */
        onBusinessPurposeChange: function (oEvent) {
            var sValue = oEvent.getParameter("value");
            this._oModel.setProperty("/businessPurpose", sValue);
            this._oModel.setProperty("/ui/charCount", sValue.length);
            this._oModel.setProperty("/ui/charCountDisplay", sValue.length + " / 1000 characters");
            
            var oResult = Validator.validateBusinessPurpose(sValue);
            
            if (oResult.valid) {
                this._oModel.setProperty("/validation/businessPurposeState", "None");
                this._oModel.setProperty("/validation/businessPurposeStateText", "");
            } else {
                this._oModel.setProperty("/validation/businessPurposeState", "Error");
                this._oModel.setProperty("/validation/businessPurposeStateText", 
                    this._oResourceBundle.getText(oResult.error));
            }
            
            // Check AI keywords
            this._checkAIRelevance();
            this._validateStep2();
        },

        /**
         * Uses AI radio button change handler
         */
        onUsesAIChange: function (oEvent) {
            var iIndex = oEvent.getParameter("selectedIndex");
            var bUsesAI = iIndex === 0; // 0 = Yes, 1 = No
            
            this._oModel.setProperty("/usesAI", bUsesAI);
            
            // Check AI relevance
            this._checkAIRelevance();
            this._validateStep2();
        },

        /**
         * Check AI relevance based on keywords
         */
        _checkAIRelevance: function () {
            var sBusinessPurpose = this._oModel.getProperty("/businessPurpose");
            var bUsesAI = this._oModel.getProperty("/usesAI");
            
            var oResult = Validator.checkAIKeywords(sBusinessPurpose);
            this._oModel.setProperty("/aiKeywordsFound", oResult.foundKeywords);
            
            // Set keywords text for display
            if (oResult.hasKeywords && bUsesAI === true) {
                this._oModel.setProperty("/aiKeywordsText", "AI keywords detected: " + oResult.foundKeywords.join(", "));
                this._oModel.setProperty("/showAIKeywords", true);
            } else {
                this._oModel.setProperty("/aiKeywordsText", "");
                this._oModel.setProperty("/showAIKeywords", false);
            }
            
            // Show warning if AI=Yes but no keywords found
            if (bUsesAI === true && !oResult.hasKeywords && Validator.isNonEmpty(sBusinessPurpose)) {
                this._oModel.setProperty("/showAIWarning", true);
            } else {
                this._oModel.setProperty("/showAIWarning", false);
            }
        },

        /**
         * Validate Step 2 and update model
         */
        _validateStep2: function () {
            var oData = this._oModel.getData();
            var bValid = Validator.canProceedStep2(oData);
            this._oModel.setProperty("/validation/step2Valid", bValid);
        },

        // ==========================================
        // STEP 3: DATA HANDLING & PRIVACY
        // ==========================================

        /**
         * Data Processing radio change handler
         */
        onDataProcessingChange: function (oEvent) {
            var iIndex = oEvent.getParameter("selectedIndex");
            var sProcessing = iIndex === 0 ? "no" : "yes";
            
            this._oModel.setProperty("/data/processing", sProcessing);
            
            // Show/hide sub-sections
            var bShowDetails = sProcessing === "yes";
            this._oModel.setProperty("/ui/showDataMovement", bShowDetails);
            this._oModel.setProperty("/ui/showSensitiveTypes", bShowDetails);
            
            // Clear sub-section values if No
            if (!bShowDetails) {
                this._oModel.setProperty("/data/movement", null);
                this._oModel.setProperty("/data/sensitiveTypes/pii", false);
                this._oModel.setProperty("/data/sensitiveTypes/confidential", false);
                this._oModel.setProperty("/data/sensitiveTypes/customer", false);
                this._oModel.setProperty("/data/sensitiveTypes/partner", false);
                this._oModel.setProperty("/data/sensitiveTypes/none", false);
                this._oModel.setProperty("/data/details", "");
            }
            
            this._validateStep3();
        },

        /**
         * Data Movement radio change handler
         */
        onDataMovementChange: function (oEvent) {
            var iIndex = oEvent.getParameter("selectedIndex");
            var aOptions = ["local", "cloud_transmit", "cloud_store"];
            
            this._oModel.setProperty("/data/movement", aOptions[iIndex]);
            this._validateStep3();
        },

        /**
         * Sensitive Type checkbox change handler
         */
        onSensitiveTypeChange: function (oEvent) {
            // If any sensitive type is checked, uncheck "None"
            var oTypes = this._oModel.getProperty("/data/sensitiveTypes");
            if (oTypes.pii || oTypes.confidential || oTypes.customer || oTypes.partner) {
                this._oModel.setProperty("/data/sensitiveTypes/none", false);
            }
            
            this._validateStep3();
        },

        /**
         * "None" checkbox change handler (mutually exclusive)
         */
        onSensitiveTypeNoneChange: function (oEvent) {
            var bSelected = oEvent.getParameter("selected");
            
            if (bSelected) {
                // Uncheck all other types
                this._oModel.setProperty("/data/sensitiveTypes/pii", false);
                this._oModel.setProperty("/data/sensitiveTypes/confidential", false);
                this._oModel.setProperty("/data/sensitiveTypes/customer", false);
                this._oModel.setProperty("/data/sensitiveTypes/partner", false);
                this._oModel.setProperty("/data/details", "");
            }
            
            this._validateStep3();
        },

        /**
         * Data Details live change handler
         */
        onDataDetailsChange: function (oEvent) {
            var sValue = oEvent.getParameter("value");
            this._oModel.setProperty("/data/details", sValue);
            
            // Check for sensitive keywords
            var oResult = Validator.checkSensitiveKeywords(sValue);
            
            if (oResult.hasKeywords) {
                this._oModel.setProperty("/validation/dataDetailsState", "Warning");
                this._oModel.setProperty("/validation/dataDetailsStateText", 
                    this._oResourceBundle.getText("dataDetailsKeywordWarning", [oResult.foundKeywords.join(", ")]));
            } else if (!Validator.isNonEmpty(sValue)) {
                this._oModel.setProperty("/validation/dataDetailsState", "Error");
                this._oModel.setProperty("/validation/dataDetailsStateText", 
                    this._oResourceBundle.getText("dataDetailsRequired"));
            } else {
                this._oModel.setProperty("/validation/dataDetailsState", "None");
                this._oModel.setProperty("/validation/dataDetailsStateText", "");
            }
            
            this._validateStep3();
        },

        /**
         * Validate Step 3 and update model
         */
        _validateStep3: function () {
            var oData = this._oModel.getData();
            var bValid = Validator.canProceedStep3(oData);
            this._oModel.setProperty("/validation/step3Valid", bValid);
        },

        // ==========================================
        // STEP 4: DEPLOYMENT ENVIRONMENT
        // ==========================================

        /**
         * Deployment checkbox change handler
         */
        onDeploymentChange: function (oEvent) {
            this._validateStep4();
        },

        /**
         * Validate Step 4 and update model
         */
        _validateStep4: function () {
            var oData = this._oModel.getData();
            var bValid = Validator.canProceedStep4(oData);
            this._oModel.setProperty("/validation/step4Valid", bValid);
        },

        // ==========================================
        // WIZARD NAVIGATION & SUBMISSION
        // ==========================================

        /**
         * Step activate handler
         */
        onStepActivate: function (oEvent) {
            var oStep = oEvent.getParameter("step");
            // Could add tracking or analytics here
        },

        /**
         * Wizard complete handler
         */
        onWizardComplete: function () {
            // Show review dialog or proceed to submit
            this.onSubmit();
        },

        /**
         * Submit form
         */
        onSubmit: function () {
            var oData = this._oModel.getData();
            
            // Final validation
            if (!Validator.canSubmit(oData)) {
                MessageBox.error(this._oResourceBundle.getText("validationError"));
                return;
            }
            
            // Prepare submission payload
            var oPayload = {
                fossName: oData.fossName,
                version: oData.version,
                repoUrl: oData.repoUrl,
                businessPurpose: oData.businessPurpose,
                usesAI: oData.usesAI,
                dataProcessing: {
                    processing: oData.data.processing,
                    movement: oData.data.movement,
                    sensitiveTypes: oData.data.sensitiveTypes,
                    details: oData.data.details
                },
                deployment: oData.deployment
            };
            
            // Show confirmation
            MessageBox.confirm(
                "Submit this component for AI compliance review?",
                {
                    title: "Confirm Submission",
                    actions: [MessageBox.Action.OK, MessageBox.Action.CANCEL],
                    emphasizedAction: MessageBox.Action.OK,
                    onClose: function (sAction) {
                        if (sAction === MessageBox.Action.OK) {
                            this._submitToBackend(oPayload);
                        }
                    }.bind(this)
                }
            );
        },

        /**
         * Submit to backend API
         */
        _submitToBackend: function (oPayload) {
            var sUrl = "http://localhost:8000/submissions";
            
            // Convert to backend format
            var oBackendPayload = {
                foss_name: oPayload.fossName,
                version: oPayload.version,
                business_purpose: oPayload.businessPurpose,
                installation_locations: this._getSelectedDeployments(oPayload.deployment),
                data_processing: {
                    has_data_processing: oPayload.dataProcessing.processing === "yes",
                    explanation: oPayload.dataProcessing.details || null
                },
                repo_url: oPayload.repoUrl
            };
            
            // Make API call
            fetch(sUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(oBackendPayload)
            })
            .then(function (response) {
                if (!response.ok) {
                    throw new Error("HTTP " + response.status);
                }
                return response.json();
            })
            .then(function (data) {
                MessageToast.show(this._oResourceBundle.getText("submitSuccess"));
                // Store submission ID and navigate to progress page
                localStorage.setItem("submission_id", data.id);
                // Could navigate to progress page here
            }.bind(this))
            .catch(function (error) {
                MessageBox.error(this._oResourceBundle.getText("submitError") + ": " + error.message);
            }.bind(this));
        },

        /**
         * Get selected deployment locations as array
         */
        _getSelectedDeployments: function (oDeployment) {
            var aSelected = [];
            if (oDeployment.laptop) aSelected.push("laptop");
            if (oDeployment.mobile) aSelected.push("mobile");
            if (oDeployment.dataCenter) aSelected.push("sap_data_center");
            if (oDeployment.prodServer) aSelected.push("sap_production_server");
            return aSelected;
        }

    });
});
