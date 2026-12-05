export type DocumentVerificationStatus =
  | 'scan_completed'
  | 'processing_failed'
  | 'pending'
  | 'verified'
  | 'review'
  | 'ai_verified'
  | 'mismatch_detected'
  | 'blurry_or_unreadable'
  | 'approved'
  | 'rejected';

export interface DocumentExtractionField {
  field: string;
  extractedValue: string;
  formValue?: string;
  matches: boolean | null;
  confidence: number | null;
}

export interface UploadedDocument {
  id: string;
  applicationId: string;
  requirementId: string;
  documentType: string;
  title: string;
  fileName: string;
  fileSizeBytes: number;
  mimeType: string;
  previewUrl: string;
  uploadedAt: string;
  status: DocumentVerificationStatus;
  aiConfidence: number | null;
  processingStatus?: DocumentVerificationStatus;
  aiNotes: string;
  extractedFields: DocumentExtractionField[];
  officerComment?: string;
}

export interface UploadDocumentPayload {
  applicationId: string;
  requirementId: string;
  documentType: string;
  title: string;
  file: File;
}
