import { createContext, useContext, useState } from 'react';
import type { ReactNode } from 'react';
export type Language = 'en' | 'hi';
const LanguageContext = createContext<{
    language: Language;
    setLanguage: (l: Language) => void;
}>({ language: 'en', setLanguage: () => { } });
export function LanguageProvider({ children }: {
    children: ReactNode;
}) {
    const [language, setLanguage] = useState<Language>('en');
    return <LanguageContext.Provider value={{ language, setLanguage }}>{children}</LanguageContext.Provider>;
}
export function useLanguage() {
    return useContext(LanguageContext);
}
export const translations = {
    en: { dashboard: 'Dashboard', services: 'Browse Services', apply: 'New Application', track: 'Track Applications', assistant: 'AI Citizen Assistant', portal: 'Citizen Services Portal', nav: 'Citizen Portal', assistantTitle: 'JanSahayak Citizen Assistant', description: 'Answers are grounded in the configured service catalogue and your own application records. No official eligibility decisions.', context: 'Context for application-specific questions (optional)', catalogue: 'Service catalogue only', contextHint: 'Application information is only retrieved for applications belonging to your account.', placeholder: 'Ask about a service, documents, procedure or selected application…', send: 'Send', retrieving: 'Retrieving information…', error: 'The assistant could not connect. Please retry or consult the service page.', disclaimer: 'The assistant may not know all departmental rules. It cannot approve applications, predict outcomes or replace official instructions.', welcome: 'Hello! I can help explain configured government services, listed requirements and your application status. I only use information available in JanSahayak and will say when I cannot find an answer.', voice: 'Voice input', speak: 'Read response aloud', stop: 'Stop speaking' },
    hi: { dashboard: 'डैशबोर्ड', services: 'सेवाएँ देखें', apply: 'नया आवेदन', track: 'आवेदन ट्रैक करें', assistant: 'AI नागरिक सहायक', portal: 'नागरिक सेवा पोर्टल', nav: 'नागरिक पोर्टल', assistantTitle: 'जनसहायक नागरिक सहायक', description: 'उत्तर उपलब्ध सेवा सूची और आपके आवेदन के रिकॉर्ड पर आधारित हैं। यह आधिकारिक पात्रता निर्णय नहीं देता।', context: 'आवेदन संबंधी प्रश्न के लिए संदर्भ (वैकल्पिक)', catalogue: 'केवल सेवा सूची', contextHint: 'आवेदन की जानकारी केवल आपके खाते के आवेदन से ली जाती है।', placeholder: 'सेवा, दस्तावेज़, प्रक्रिया या आवेदन के बारे में पूछें…', send: 'भेजें', retrieving: 'जानकारी खोज रहा है…', error: 'सहायक से संपर्क नहीं हो पाया। कृपया पुनः प्रयास करें या सेवा पृष्ठ देखें।', disclaimer: 'सहायक सभी विभागीय नियम नहीं जान सकता। यह आवेदन स्वीकृत नहीं करता और आधिकारिक निर्देशों का विकल्प नहीं है।', welcome: 'नमस्ते! मैं सरकारी सेवाओं, आवश्यक दस्तावेज़ों और आपके आवेदन की स्थिति समझने में मदद कर सकता हूँ। मैं जनसहायक में उपलब्ध जानकारी पर ही उत्तर देता हूँ।', voice: 'आवाज़ से प्रश्न', speak: 'उत्तर सुनें', stop: 'आवाज़ रोकें' }
} as const;
