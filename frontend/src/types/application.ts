import type { UploadedDocument } from './document';
export type ApplicationStatus = 'draft' | 'documents_pending' | 'ai_verifying' | 'under_officer_review' | 'action_required' | 'approved' | 'rejected';
export interface VerificationFinding {
    id: string;
    type: string;
    status?: string;
    checkStatus?: string;
    severity: 'high' | 'medium' | 'low' | 'info';
    title: string;
    description: string;
    fieldAffected?: string;
}
export interface AIVerificationReport {
    submissionPending?: boolean;
    processingStatus?: string;
    suggestions?: Array<{
        field: string;
        label: string;
        value: string;
        documentId: string;
    }>;
    generatedAt: string;
    overallScore: number | null;
    checkCounts?: {
        passed: number;
        review: number;
    };
    eligibilityPassed: boolean;
    completenessScore: number;
    consistencyScore: number | null;
    summary: string;
    missingDocuments: string[];
    findings: VerificationFinding[];
    recommendedAction: 'recommend_approve' | 'manual_review' | 'request_documents' | 'recommend_reject';
    documents?: VerificationDocumentReport[];
    consistencyDetails?: unknown;
    verificationRunId?: string;
}
export interface VerificationDocumentReport {
    documentId: string;
    documentType?: string;
    classification?: { predicted?: string | null; evidence?: string[]; status?: string; matched_categories?: string[]; matched_rules?: Record<string, string[]>; missing_rule_fields?: Record<string, string[]>; supported_types?: string[] };
    feedback?: Array<{ field: string; status: string; message: string }>;
    ocrEngine?: string;
    ocrStatus?: string;
    ocrFlags?: string[];
    ocrPages?: Array<{
        page?: number;
        text?: string;
        flags?: string[];
        [key: string]: unknown;
    }>;
    ocrText?: string;
    fields?: Record<string, unknown>;
    fieldDetails?: Record<string, {
        evidence?: string;
        value?: unknown;
        pages?: number[];
        confidence?: number;
        page?: number;
        evidence_valid?: boolean;
        [key: string]: unknown;
    }>;
    extractionStatus?: string;
    promptVersion?: string;
    notes?: string;
}
export interface TimelineEvent {
    id: string;
    timestamp: string;
    stage: string;
    actor: string;
    description: string;
    state: 'completed' | 'active' | 'warning' | 'danger';
}
export interface Application {
    id: string;
    referenceNumber: string;
    citizenId: string;
    citizenName: string;
    citizenEmail: string;
    serviceId: string;
    serviceName: string;
    department: string;
    status: ApplicationStatus;
    submittedAt: string;
    updatedAt: string;
    assignedOfficerId?: string;
    assignedOfficerName?: string;
    formData: Record<string, string | number>;
    documents: UploadedDocument[];
    aiReport?: AIVerificationReport;
    officerRemarks?: string;
    requestedDocuments?: string[];
    timeline: TimelineEvent[];
}
export interface CreateApplicationPayload {
    serviceId: string;
    formData: Record<string, string | number>;
}
export interface OfficerDecisionPayload {
    decision: 'approved' | 'rejected' | 'action_required';
    remarks: string;
    requestedDocuments?: string[];
}
