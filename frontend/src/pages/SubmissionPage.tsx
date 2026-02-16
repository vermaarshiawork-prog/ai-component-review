import React, { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { createSubmission } from '@services/api'
import type { SubmissionCreateRequest, InstallationLocation } from '@app-types/api'

// AI-related keywords for validation
const AI_KEYWORDS = [
  'model', 'ml', 'machine learning', 'training', 'inference', 'llm', 'nlp',
  'computer vision', 'classification', 'prediction', 'neural', 'deep learning',
  'ai', 'artificial intelligence', 'transformer', 'embedding', 'vector',
  'chatbot', 'generative', 'gpt', 'bert', 'rag', 'fine-tuning', 'reinforcement'
]

// Data processing sensitive keywords
const DATA_KEYWORDS = ['personal', 'confidential', 'internal', 'customer data', 'partner-related data', 'pii', 'sensitive']

const INSTALLATION_OPTIONS: { value: InstallationLocation; label: string }[] = [
  { value: 'laptop', label: 'Laptop' },
  { value: 'mobile', label: 'Mobile' },
  { value: 'sap_data_center', label: 'SAP Data Center' },
  { value: 'sap_production_server', label: 'SAP Production Server' },
]

// Field info tooltips
const FIELD_INFO = {
  foss_name: 'Enter the exact FOSS (Free and Open Source Software) name. Must be alphanumeric with dashes, underscores, or spaces.',
  version: 'Enter the version number in format X.Y or X.Y.Z (e.g., 1.2.0). Only numbers and dots allowed.',
  business_purpose: 'Describe the purpose of using this FOSS component. Must clearly describe an AI-related purpose (e.g., model training, ML inference, NLP processing). Maximum 1000 characters.',
  installation: 'Select all locations where this software will be installed. At least one option must be selected.',
  data_processing: 'Indicate if the product has features for processing personal or sensitive data in the cloud (outside SAP-owned or SAP-rented hyperscaler systems).',
  data_explanation: 'Describe the types of data processed. If it includes personal, confidential, or customer data, provide detailed justification.',
  repo_url: 'Public Git repository URL ending with .git (e.g., https://github.com/org/repo.git)',
}

// Info icon tooltip component
function InfoIcon({ text }: { text: string }) {
  const [show, setShow] = useState(false)
  return (
    <span 
      className="info-icon-wrapper"
      onMouseEnter={() => setShow(true)}
      onMouseLeave={() => setShow(false)}
    >
      <span className="info-icon">ℹ️</span>
      {show && <span className="info-tooltip">{text}</span>}
    </span>
  )
}

function containsAIKeywords(text: string): boolean {
  const lower = text.toLowerCase()
  return AI_KEYWORDS.some(kw => lower.includes(kw))
}

function containsDataKeywords(text: string): boolean {
  const lower = text.toLowerCase()
  return DATA_KEYWORDS.some(kw => lower.includes(kw))
}

function isValidVersion(v: string): boolean {
  return /^\d+\.\d+(\.\d+)?$/.test(v)
}

function isValidFossName(name: string): boolean {
  return /^[a-zA-Z0-9\-_ ]+$/.test(name) && name.trim().length > 0
}

export default function SubmissionPage() {
  const navigate = useNavigate()

  const [fossName, setFossName] = useState('')
  const [version, setVersion] = useState('')
  const [businessPurpose, setBusinessPurpose] = useState('')
  const [installationLocations, setInstallationLocations] = useState<InstallationLocation[]>([])
  const [hasDataProcessing, setHasDataProcessing] = useState<boolean | null>(null)
  const [dataExplanation, setDataExplanation] = useState('')
  const [repoUrl, setRepoUrl] = useState('')

  const [errors, setErrors] = useState<Record<string, string>>({})
  const [touched, setTouched] = useState<Record<string, boolean>>({})
  const [submitting, setSubmitting] = useState(false)

  // Refs for focusing on error fields
  const fieldRefs = {
    foss_name: useRef<HTMLInputElement>(null),
    version: useRef<HTMLInputElement>(null),
    business_purpose: useRef<HTMLTextAreaElement>(null),
    installation_locations: useRef<HTMLFieldSetElement>(null),
    data_processing: useRef<HTMLFieldSetElement>(null),
    repo_url: useRef<HTMLInputElement>(null),
  }

  function toggleLocation(loc: InstallationLocation) {
    setInstallationLocations(prev =>
      prev.includes(loc) ? prev.filter(l => l !== loc) : [...prev, loc]
    )
    setTouched(prev => ({ ...prev, installation_locations: true }))
  }

  // Validate a single field
  function validateField(field: string): string | null {
    switch (field) {
      case 'foss_name':
        if (!fossName.trim()) return 'FOSS Name is required.'
        if (!isValidFossName(fossName)) return 'FOSS Name must be alphanumeric (-, _, spaces allowed).'
        return null
      case 'version':
        if (!version.trim()) return 'Version is required.'
        if (!isValidVersion(version)) return 'Version must be in format X.Y or X.Y.Z (numbers and dots only).'
        return null
      case 'business_purpose':
        if (!businessPurpose.trim()) return 'Business Purpose is required.'
        if (businessPurpose.length > 1000) return 'Business Purpose must be 1000 characters or less.'
        if (!containsAIKeywords(businessPurpose)) return 'Your purpose does not appear to involve AI usage. Please submit a non-AI request instead.'
        return null
      case 'installation_locations':
        if (installationLocations.length === 0) return 'Select at least one installation location.'
        return null
      case 'data_processing':
        if (hasDataProcessing === null) return 'Please indicate if the software processes personal or sensitive data.'
        if (hasDataProcessing && !dataExplanation.trim()) return 'Please explain the types of data processed.'
        return null
      case 'repo_url':
        if (!repoUrl.trim()) return 'Repository URL is required.'
        if (!/^https?:\/\/.+\.git$/.test(repoUrl)) return 'Repo URL must be a valid .git URL.'
        return null
      default:
        return null
    }
  }

  // Handle blur: mark touched and validate
  function handleBlur(field: string) {
    setTouched(prev => ({ ...prev, [field]: true }))
    const err = validateField(field)
    setErrors(prev => {
      const next = { ...prev }
      if (err) next[field] = err
      else delete next[field]
      return next
    })
  }

  // Check if a field should be disabled (previous fields have errors)
  function isFieldDisabled(field: string): boolean {
    const fieldOrder = ['foss_name', 'version', 'business_purpose', 'installation_locations', 'data_processing', 'repo_url']
    const idx = fieldOrder.indexOf(field)
    if (idx === 0) return false
    
    for (let i = 0; i < idx; i++) {
      const prevField = fieldOrder[i]
      const prevTouched = touched[prevField]
      const prevError = validateField(prevField)
      // If previous field is touched and has error, disable this field
      if (prevTouched && prevError) return true
      // If previous field is not touched and empty, disable this field
      if (!prevTouched) {
        const isEmpty = checkFieldEmpty(prevField)
        if (isEmpty) return true
      }
    }
    return false
  }

  function checkFieldEmpty(field: string): boolean {
    switch (field) {
      case 'foss_name': return !fossName.trim()
      case 'version': return !version.trim()
      case 'business_purpose': return !businessPurpose.trim()
      case 'installation_locations': return installationLocations.length === 0
      case 'data_processing': return hasDataProcessing === null
      case 'repo_url': return !repoUrl.trim()
      default: return false
    }
  }

  // Full validation for submit
  function validateAll(): boolean {
    const fields = ['foss_name', 'version', 'business_purpose', 'installation_locations', 'data_processing', 'repo_url']
    const newErrors: Record<string, string> = {}
    let firstErrorField: string | null = null

    for (const field of fields) {
      const err = validateField(field)
      if (err) {
        newErrors[field] = err
        if (!firstErrorField) firstErrorField = field
      }
    }

    setErrors(newErrors)
    setTouched(Object.fromEntries(fields.map(f => [f, true])))

    // Focus first error field
    if (firstErrorField && fieldRefs[firstErrorField as keyof typeof fieldRefs]?.current) {
      fieldRefs[firstErrorField as keyof typeof fieldRefs].current?.focus()
    }

    return Object.keys(newErrors).length === 0
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!validateAll()) return

    const payload: SubmissionCreateRequest = {
      foss_name: fossName.trim(),
      version: version.trim(),
      business_purpose: businessPurpose.trim(),
      installation_locations: installationLocations,
      data_processing: {
        has_data_processing: hasDataProcessing ?? false,
        explanation: dataExplanation.trim() || undefined,
      },
      repo_url: repoUrl.trim(),
    }

    setSubmitting(true)
    try {
      const res = await createSubmission(payload)
      localStorage.setItem('submission_id', res.id)
      navigate('/progress')
    } catch (err) {
      alert('Submission failed. Please check inputs and try again.')
    } finally {
      setSubmitting(false)
    }
  }

  const showDataWarning = hasDataProcessing === true && dataExplanation.trim() && containsDataKeywords(dataExplanation)

  return (
    <div className="page">
      <h2>Submit a Component to AI Component Review</h2>

      <form onSubmit={onSubmit} className="form">
        {/* FOSS Name */}
        <div className="field-group">
          <div className="field-label">
            <span>FOSS Name <span className="required">*</span></span>
            <InfoIcon text={FIELD_INFO.foss_name} />
          </div>
          <input
            ref={fieldRefs.foss_name}
            value={fossName}
            onChange={e => setFossName(e.target.value)}
            onBlur={() => handleBlur('foss_name')}
            placeholder="e.g., TensorFlow"
            className={errors.foss_name && touched.foss_name ? 'input-error' : ''}
          />
          {errors.foss_name && touched.foss_name && <span className="error">{errors.foss_name}</span>}
        </div>

        {/* Version */}
        <div className={`field-group ${isFieldDisabled('version') ? 'disabled' : ''}`}>
          <div className="field-label">
            <span>Version <span className="required">*</span></span>
            <InfoIcon text={FIELD_INFO.version} />
          </div>
          <input
            ref={fieldRefs.version}
            value={version}
            onChange={e => setVersion(e.target.value)}
            onBlur={() => handleBlur('version')}
            placeholder="e.g., 1.2.0"
            disabled={isFieldDisabled('version')}
            className={errors.version && touched.version ? 'input-error' : ''}
          />
          {errors.version && touched.version && <span className="error">{errors.version}</span>}
        </div>

        {/* Business Purpose */}
        <div className={`field-group ${isFieldDisabled('business_purpose') ? 'disabled' : ''}`}>
          <div className="field-label">
            <span>Business Purpose <span className="required">*</span></span>
            <InfoIcon text={FIELD_INFO.business_purpose} />
            <span className="char-count">{businessPurpose.length}/1000</span>
          </div>
          <textarea
            ref={fieldRefs.business_purpose}
            value={businessPurpose}
            onChange={e => setBusinessPurpose(e.target.value)}
            onBlur={() => handleBlur('business_purpose')}
            maxLength={1000}
            rows={4}
            placeholder="Describe the AI-related purpose..."
            disabled={isFieldDisabled('business_purpose')}
            className={errors.business_purpose && touched.business_purpose ? 'input-error' : ''}
          />
          {errors.business_purpose && touched.business_purpose && <span className="error">{errors.business_purpose}</span>}
        </div>

        {/* Installation Locations */}
        <fieldset 
          ref={fieldRefs.installation_locations}
          className={`card-section ${isFieldDisabled('installation_locations') ? 'disabled' : ''}`}
          disabled={isFieldDisabled('installation_locations')}
        >
          <div className="field-label">
            <legend>Where Will the Software Be Installed? <span className="required">*</span></legend>
            <InfoIcon text={FIELD_INFO.installation} />
          </div>
          <div className="checkbox-group">
            {INSTALLATION_OPTIONS.map(opt => (
              <label key={opt.value} className="checkbox-label">
                <input
                  type="checkbox"
                  checked={installationLocations.includes(opt.value)}
                  onChange={() => toggleLocation(opt.value)}
                  disabled={isFieldDisabled('installation_locations')}
                />
                {opt.label}
              </label>
            ))}
          </div>
          {errors.installation_locations && touched.installation_locations && (
            <span className="error">{errors.installation_locations}</span>
          )}
        </fieldset>

        {/* Data Processing - Enhanced Card Section */}
        <fieldset 
          ref={fieldRefs.data_processing}
          className={`card-section data-processing-card ${isFieldDisabled('data_processing') ? 'disabled' : ''}`}
          disabled={isFieldDisabled('data_processing')}
        >
          <div className="field-label">
            <legend>Data Processing <span className="required">*</span></legend>
            <InfoIcon text={FIELD_INFO.data_processing} />
          </div>

          <div className="data-processing-content">
            <div className="radio-group">
              <label className="radio-label">
                <input
                  type="radio"
                  name="data_processing"
                  checked={hasDataProcessing === true}
                  onChange={() => {
                    setHasDataProcessing(true)
                    setTouched(prev => ({ ...prev, data_processing: true }))
                  }}
                  disabled={isFieldDisabled('data_processing')}
                />
                <span>Yes, it has data processing features</span>
              </label>
              <label className="radio-label">
                <input
                  type="radio"
                  name="data_processing"
                  checked={hasDataProcessing === false}
                  onChange={() => {
                    setHasDataProcessing(false)
                    setDataExplanation('')
                    setTouched(prev => ({ ...prev, data_processing: true }))
                  }}
                  disabled={isFieldDisabled('data_processing')}
                />
                <span>No data processing</span>
              </label>
            </div>

            {hasDataProcessing === true && (
              <div className="sub-section">
                <div className="field-label sub-label">
                  <span>Explain the types of data processed:</span>
                  <InfoIcon text={FIELD_INFO.data_explanation} />
                </div>
                <textarea
                  value={dataExplanation}
                  onChange={e => setDataExplanation(e.target.value)}
                  onBlur={() => handleBlur('data_processing')}
                  rows={3}
                  placeholder="Describe personal, confidential, or sensitive data..."
                  disabled={isFieldDisabled('data_processing')}
                />
                {showDataWarning && (
                  <div className="warning">
                    ⚠️ Sensitive data keywords detected. Please ensure you provide a detailed justification for processing this data.
                  </div>
                )}
              </div>
            )}

            {hasDataProcessing === false && (
              <div className="sub-section muted">
                ✓ No personal or sensitive data processing indicated.
              </div>
            )}
          </div>

          {errors.data_processing && touched.data_processing && (
            <span className="error">{errors.data_processing}</span>
          )}
        </fieldset>

        {/* Repository URL */}
        <div className={`field-group ${isFieldDisabled('repo_url') ? 'disabled' : ''}`}>
          <div className="field-label">
            <span>Repository URL <span className="required">*</span></span>
            <InfoIcon text={FIELD_INFO.repo_url} />
          </div>
          <input
            ref={fieldRefs.repo_url}
            value={repoUrl}
            onChange={e => setRepoUrl(e.target.value)}
            onBlur={() => handleBlur('repo_url')}
            placeholder="https://github.com/org/repo.git"
            disabled={isFieldDisabled('repo_url')}
            className={errors.repo_url && touched.repo_url ? 'input-error' : ''}
          />
          {errors.repo_url && touched.repo_url && <span className="error">{errors.repo_url}</span>}
        </div>

        <button type="submit" disabled={submitting}>
          {submitting ? 'Submitting…' : 'Submit & Start Review'}
        </button>
      </form>

      <style>{`
        .page { padding: 2rem; max-width: 700px; margin: 0 auto; }
        h2 { margin-bottom: 1.5rem; color: #1a1a1a; }
        
        .form { display: flex; flex-direction: column; gap: 1.5rem; }
        
        .field-group { display: flex; flex-direction: column; gap: 0.5rem; }
        .field-group.disabled { opacity: 0.5; pointer-events: none; }
        
        .field-label {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          font-weight: 500;
          color: #333;
        }
        .field-label legend { font-weight: 600; margin: 0; padding: 0; }
        
        .required { color: #c00; }
        .char-count { margin-left: auto; font-size: 0.8rem; color: #888; font-weight: 400; }
        
        /* Info Icon & Tooltip */
        .info-icon-wrapper { position: relative; display: inline-flex; cursor: help; }
        .info-icon { font-size: 0.9rem; opacity: 0.7; }
        .info-tooltip {
          position: absolute;
          left: 50%;
          bottom: 100%;
          transform: translateX(-50%);
          background: #333;
          color: #fff;
          padding: 0.5rem 0.75rem;
          border-radius: 6px;
          font-size: 0.8rem;
          font-weight: 400;
          white-space: normal;
          width: 280px;
          max-width: 90vw;
          z-index: 100;
          box-shadow: 0 2px 8px rgba(0,0,0,0.2);
          margin-bottom: 6px;
          line-height: 1.4;
        }
        .info-tooltip::after {
          content: '';
          position: absolute;
          top: 100%;
          left: 50%;
          transform: translateX(-50%);
          border: 6px solid transparent;
          border-top-color: #333;
        }
        
        /* Inputs */
        input, textarea {
          padding: 0.6rem 0.75rem;
          border: 1px solid #ccc;
          border-radius: 6px;
          font-size: 1rem;
          transition: border-color 0.2s, box-shadow 0.2s;
        }
        input:focus, textarea:focus {
          outline: none;
          border-color: #0066cc;
          box-shadow: 0 0 0 3px rgba(0,102,204,0.1);
        }
        input.input-error, textarea.input-error {
          border-color: #c00;
        }
        textarea { resize: vertical; min-height: 80px; }
        input:disabled, textarea:disabled { background: #f5f5f5; cursor: not-allowed; }
        
        /* Card Sections */
        .card-section {
          border: 1px solid #e0e0e0;
          border-radius: 8px;
          padding: 1rem 1.25rem;
          background: #fafafa;
        }
        .card-section.disabled { opacity: 0.5; }
        .card-section legend { font-size: 1rem; }
        
        /* Data Processing Enhanced */
        .data-processing-card { background: #f8fafc; }
        .data-processing-content { margin-top: 0.75rem; }
        
        .radio-group { display: flex; flex-direction: column; gap: 0.6rem; }
        .radio-label {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          cursor: pointer;
          padding: 0.5rem 0.75rem;
          border-radius: 6px;
          transition: background 0.15s;
        }
        .radio-label:hover { background: rgba(0,0,0,0.03); }
        .radio-label input[type="radio"] { margin: 0; }
        
        .sub-section {
          margin-top: 1rem;
          padding: 1rem;
          background: #fff;
          border: 1px solid #e0e0e0;
          border-radius: 6px;
        }
        .sub-section.muted {
          color: #666;
          font-size: 0.9rem;
          background: #f0f9f0;
          border-color: #c3e6c3;
        }
        .sub-label { margin-bottom: 0.5rem; font-weight: 400; }
        
        /* Checkbox Group */
        .checkbox-group { display: flex; flex-direction: column; gap: 0.5rem; margin-top: 0.75rem; }
        .checkbox-label {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          cursor: pointer;
          padding: 0.4rem 0;
        }
        .checkbox-label input[type="checkbox"] { margin: 0; }
        
        /* Error & Warning */
        .error { color: #c00; font-size: 0.85rem; margin-top: 0.25rem; }
        .warning {
          background: #fff3cd;
          border: 1px solid #ffc107;
          color: #856404;
          padding: 0.6rem 0.75rem;
          border-radius: 6px;
          margin-top: 0.5rem;
          font-size: 0.85rem;
        }
        
        /* Submit Button */
        button[type="submit"] {
          padding: 0.85rem 2rem;
          background: #0066cc;
          color: white;
          border: none;
          border-radius: 6px;
          font-size: 1rem;
          font-weight: 500;
          cursor: pointer;
          transition: background 0.2s;
          margin-top: 0.5rem;
        }
        button[type="submit"]:hover:not(:disabled) { background: #0055aa; }
        button[type="submit"]:disabled { background: #999; cursor: not-allowed; }
      `}</style>
    </div>
  )
}
