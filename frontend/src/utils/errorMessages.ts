// Central user-facing error policy. Never expose arbitrary server or transport messages.
const knownMessages: Record<string, string> = {
    "Password exceeds 72 UTF-8 bytes": "Your password is too long. Choose a shorter password.",
    "Application is finalized": "Application is finalized.",
    "Application is not assigned to you": "Application is not assigned to you.",
    "Only the applicant may change documents": "Only the applicant may change documents.",
    "Documents cannot be changed during review": "Documents cannot be changed during review.",
    "Authentication required": "Authentication required.",
    "Invalid or inactive account": "Invalid or inactive account.",
    "Insufficient permissions": "You do not have permission to perform this action.",
    "The uploaded file is empty.": "The uploaded file is empty.",
    "File exceeds 10 MB.": "File exceeds 10 MB.",
    "Unsupported file type or extension/MIME mismatch.": "Choose a supported file with the correct extension.",
    "File signature does not match the declared file type.": "The file contents do not match its format. Please upload a valid file.",
    "Encrypted PDFs are not supported.": "Encrypted PDFs are not supported.",
    "PDF contains no pages.": "PDF contains no pages.",
    "PDF is corrupted or invalid.": "PDF is corrupted or invalid.",
    "Image is corrupted or invalid.": "Image is corrupted or invalid.",
    "Stored document unavailable": "Stored document unavailable.",
    "Wallet item not found": "Wallet item not found.",
    "Document not found": "Document not found.",
    "Only individually officer-verified documents from approved applications may be saved": "Only individually officer-verified documents from approved applications may be saved.",
    "Application not found": "Application not found.",
    "Wallet document does not match this requirement": "Wallet document does not match this requirement.",
    "Remove existing document before reuse": "Remove existing document before reuse.",
    "Document integrity check failed": "Document integrity check failed.",
    "Document exceeds requirement size limit": "Document exceeds requirement size limit.",
    "Unsupported requirement format": "Unsupported requirement format.",
    "Identical document already uploaded": "Identical document already uploaded.",
    "Not your application": "You do not have access to this application.",
    "Only citizens may create applications": "Only citizens may create applications.",
    "Service not found": "Service not found.",
    "User not found": "User not found.",
    "Email exists": "This email is already registered. Use a different email address.",
    "Verification in progress": "Verification in progress.",
    "Select an active officer": "Select an active officer.",
    "Public registration is citizen-only": "Public registration is citizen-only.",
    "Email already registered": "This email is already registered. Sign in or use a different email address.",
    "Invalid email or password": "Invalid Email or Password",
    "Account inactive": "Your account is inactive. Contact an administrator.",
    "Document requirement does not belong to this application's service": "Document requirement does not belong to this application's service.",
    "Document type does not match the selected requirement": "Document type does not match the selected requirement.",
    "File exceeds the requirement size limit": "The file is too large. Choose a smaller file.",
    "File format is not accepted for this requirement": "This file format is not accepted for this document. Choose a supported format.",
    "Document file not found": "Document file not found.",
    "Document inspection requires officer review": "Document inspection requires officer review.",
    "Invalid document inspection status": "Invalid document inspection status.",
    "Upload must be a valid multipart/form-data request": "The upload could not be read. Please select the file again.",
    "The 'file' field must contain an uploaded file": "The 'file' field must contain an uploaded file.",
    "An identical document is already uploaded to this application": "An identical document is already uploaded to this application.",
    "Citizen assistant is available to citizen accounts only": "Citizen assistant is available to citizen accounts only.",
    "Application is not ready for officer decision": "Application is not ready for officer decision.",
    "Invalid decision": "Invalid decision.",
    "Decision remarks are required": "Decision remarks are required.",
    "Application is not ready for review": "Application is not ready for review.",
    "Run verification before reviewing findings": "Run verification before reviewing findings.",
    "Individually verify all mandatory documents before approval": "Individually verify all mandatory documents before approval.",
    "Forbidden": "You do not have permission to perform this action.",
    "Application is already under officer review": "Application is already under officer review.",
    "Verification run not found": "Verification run not found.",
    "Application already processing": "Application already processing.",
    "Application already under review": "Application already under review.",
    "Application state changed; retry": "The application has changed. Refresh the page and try again.",
    "Job not found": "Verification job not found. Please reopen the application.",
    "Only the applicant can confirm suggestions": "Only the applicant can confirm suggestions.",
    "Run a fresh pre-check before confirming": "Run a fresh pre-check before confirming.",
    "Upload missing mandatory documents first": "Upload missing mandatory documents first.",
    "Documents changed; rerun pre-check": "Documents changed; rerun pre-check.",
    "Verification queue unavailable; retry later": "Verification is temporarily unavailable. Please try again later.",
    "Unknown form field": "Unknown form field.",
    "Invalid selection": "Invalid selection.",
    "Field too long": "Field too long.",
    "Invalid numeric field": "Invalid numeric field.",
    "Requested government service was not found.": "Requested government service was not found.",
    "Application not found.": "Application not found.",
    "You must be signed in to submit an application.": "You must be signed in to submit an application.",
    "Selected service does not exist.": "Selected service does not exist.",
    "Verification failed. Please retry.": "Verification failed. Please retry.",
    "Verification still processing. Reopen the application to check its status.": "Verification still processing. Reopen the application to check its status.",
    "User not found.": "User not found.",
    "User with this email already exists.": "User with this email already exists.",
    "Document not found.": "Document not found.",
    "PDF exceeds 30 pages.": "Please upload a PDF with no more than 30 pages."
};
type ErrorInfo = {
    message?: unknown;
    code?: unknown;
    isAxiosError?: boolean;
    config?: {
        url?: string;
    };
    response?: {
        status?: number;
        data?: {
            detail?: unknown;
        };
    };
};
const known = (value: unknown): string | undefined => typeof value === 'string' && Object.prototype.hasOwnProperty.call(knownMessages, value) ? knownMessages[value] : undefined;
export function getErrorMessage(error: unknown, fallback = 'Something went wrong. Please try again.'): string {
    if (!error || typeof error !== 'object')
        return fallback;
    const e = error as ErrorInfo;
    const status = e.response?.status;
    const detail = e.response?.data?.detail;
    if (status === 401)
        return /(?:^|\/)auth\/login\/?(?:\?|$)/.test(e.config?.url || '') ? 'Invalid Email or Password' : 'Your session has expired. Please sign in again.';
    if (status === 503 && detail === 'Verification queue unavailable; retry later')
        return known(detail)!;
    if (status && status >= 500)
        return 'The service is temporarily unavailable. Please try again later.';
    if (status === 422 || (status === 400 && Array.isArray(detail))) {
        // Pydantic messages may contain submitted values or internal context. Only expose safe field labels.
        const fields = Array.isArray(detail) ? detail.flatMap((item: {
            loc?: unknown;
        }) => {
            const loc = item?.loc;
            const field = Array.isArray(loc) ? loc[loc.length - 1] : null;
            return typeof field === 'string' && /^[a-zA-Z][a-zA-Z0-9_]{0,39}$/.test(field) && !['body', 'query', 'path'].includes(field) ? [field.replace(/_/g, ' ').replace(/([a-z])([A-Z])/g, '$1 $2')] : [];
        }) : [];
        return fields.length ? `Please check the following fields: ${[...new Set(fields)].join(', ')}.` : 'Please check the information you entered and try again.';
    }
    if (status) {
        const safe = known(detail);
        if (safe)
            return safe;
        if (typeof detail === 'string' && /^Required field missing: [a-zA-Z][a-zA-Z0-9_]{0,39}$/.test(detail))
            return `Please complete the required field: ${detail.split(': ')[1].replace(/_/g, ' ').replace(/([a-z])([A-Z])/g, '$1 $2')}.`;
        if (status === 403)
            return 'You do not have permission to perform this action.';
        if (status === 404)
            return 'The requested record could not be found. Refresh the page and try again.';
        if (status === 409)
            return 'This action conflicts with the current record. Refresh the page and try again.';
        if (status === 413)
            return 'The file is too large. Choose a smaller file.';
        if (status === 415)
            return 'This file format is not supported.';
        if (status === 429)
            return 'Too many requests. Please wait a moment and try again.';
        if (status === 408)
            return 'The request timed out. Please try again.';
        if (status === 400)
            return 'Please check your information and try again.';
        return fallback;
    }
    if (e.code === 'ECONNABORTED' || e.code === 'ETIMEDOUT')
        return 'The request took too long. Please try again.';
    if (e.code === 'ERR_CANCELED')
        return 'The request was cancelled. Please try again.';
    if (e.isAxiosError)
        return 'Unable to connect to the server. Check your connection and try again.';
    return known(e.message) || fallback;
}
