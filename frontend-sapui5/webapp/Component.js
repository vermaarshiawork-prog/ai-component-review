sap.ui.define([
    "sap/ui/core/UIComponent",
    "sap/ui/model/json/JSONModel",
    "sap/ui/Device"
], function (UIComponent, JSONModel, Device) {
    "use strict";

    return UIComponent.extend("ai.review.Component", {

        metadata: {
            manifest: "json"
        },

        init: function () {
            // Call the base component's init function
            UIComponent.prototype.init.apply(this, arguments);

            // Initialize the form data model
            var oFormModel = new JSONModel({
                // Step 1: Component Identification
                fossName: "",
                version: "",
                repoUrl: "",
                repoReachable: null, // null = not checked, true/false = result
                
                // Step 2: Business Purpose & AI Relevance
                businessPurpose: "",
                usesAI: null, // null = not selected, true/false
                aiKeywordsFound: [],
                aiKeywordsText: "",
                showAIKeywords: false,
                showAIWarning: false,
                
                // Step 3: Data Handling & Privacy
                data: {
                    processing: null, // null = not selected, "yes"/"no"
                    movement: null, // "local", "cloud_transmit", "cloud_store"
                    sensitiveTypes: {
                        pii: false,
                        confidential: false,
                        customer: false,
                        partner: false,
                        none: false
                    },
                    details: ""
                },
                
                // Step 4: Deployment Environment
                deployment: {
                    laptop: false,
                    mobile: false,
                    dataCenter: false,
                    prodServer: false
                },
                
                // Validation state
                validation: {
                    step1Valid: false,
                    step2Valid: false,
                    step3Valid: false,
                    step4Valid: false,
                    fossNameState: "None",
                    fossNameStateText: "",
                    versionState: "None",
                    versionStateText: "",
                    repoUrlState: "None",
                    repoUrlStateText: "",
                    businessPurposeState: "None",
                    businessPurposeStateText: "",
                    usesAIState: "None",
                    dataDetailsState: "None",
                    dataDetailsStateText: ""
                },
                
                // UI state
                ui: {
                    charCount: 0,
                    maxChars: 1000,
                    charCountDisplay: "0 / 1000 characters",
                    showDataMovement: false,
                    showSensitiveTypes: false,
                    versionSuggestion: ""
                }
            });
            
            this.setModel(oFormModel);

            // Set device model
            var oDeviceModel = new JSONModel(Device);
            oDeviceModel.setDefaultBindingMode("OneWay");
            this.setModel(oDeviceModel, "device");
        }
    });
});
