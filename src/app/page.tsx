'use client';

import { useState } from 'react';
import { BrainCircuit, Loader2 } from 'lucide-react';
import { InputForm } from '@/components/input-form';
import { ReportDisplay } from '@/components/report-display';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import type { ReportData, StructuredItem, Tag } from '@/lib/types';
import { extractInsightsAction } from '@/app/actions';

export default function Home() {
  const [reportData, setReportData] = useState<ReportData | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingSummary, setIsLoadingSummary] = useState(false);
  const [isLoadingAttack, setIsLoadingAttack] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [streamingSummary, setStreamingSummary] = useState<string | null>(null);
  const [streamingAttackPattern, setStreamingAttackPattern] = useState<string | null>(null);
  const [items, setItems] = useState<StructuredItem[]>([]);
  const [tags, setTags] = useState<Tag[]>([]);

  const handleFormSubmit = async (formData: FormData) => {
    setIsLoading(true);
    setError(null);
    setReportData(null);
    setStreamingSummary('');
    setStreamingAttackPattern('');
    setItems([]);
    setTags([]);

  try {
    // First, POST to backend /process_data to extract and prepare report content
    const placeholderResult = await extractInsightsAction(formData);
    if (placeholderResult.success) {
      setReportData({
        ...placeholderResult.data,
        summary: { summary: '' },
      });
    } else {
      throw new Error(placeholderResult.error);
    }

    // After backend processing completes, briefly wait for file writes then start streaming summary
    // Wait a short time for backend to flush output files
    await new Promise((r) => setTimeout(r, 500));

    // Start streaming summary via Next.js proxy
    setIsLoadingSummary(true);
    const res = await fetch('/api/summary', { 
      method: 'GET'
    });
    if (!res.ok) {
      const errorText = await res.text().catch(() => 'Unknown error');
      throw new Error(`Failed to start summary stream: ${res.status} ${errorText}`);
    }
    
    // Check if response is JSON (cached data) or stream
    const summaryContentType = res.headers.get('content-type');
    if (summaryContentType && summaryContentType.includes('application/json')) {
      // Handle cached JSON response
      const jsonData = await res.json();
      if (jsonData.summary?.summary) {
        const summaryText = jsonData.summary.summary;
        setStreamingSummary(summaryText);
        // If this is a CTI validation error, stop processing
        if (summaryText.includes("The report is not a CTI report")) {
          setIsLoadingSummary(false);
          return; // Stop all subsequent processing
        }
      }
      setIsLoadingSummary(false);
    } else {
      // Handle streaming response
      if (!res.body) {
        throw new Error('No response body from summary endpoint');
      }
      
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let watchdog: ReturnType<typeof setInterval> | undefined;
      try {
        let summary = '';
        let lastChunkAt = Date.now();
        const stallMs = 180000; // 3 minutes inactivity watchdog
        watchdog = setInterval(() => {
          if (Date.now() - lastChunkAt > stallMs) {
            try { reader.cancel(); } catch {}
          }
        }, 10000);
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          const chunk = dec.decode(value, { stream: true });
          summary += chunk;
          setStreamingSummary(summary);
          lastChunkAt = Date.now();
        }
      } finally {
        try { await reader.cancel(); } catch (e) {}
        try { if (watchdog) clearInterval(watchdog); } catch {}
        setIsLoadingSummary(false);
      }
    }
    // Fetch each piece incrementally and update UI as soon as it arrives
    try {
      const tableRes = await fetch('/api/table_data');
      if (tableRes.ok) {
        const tableJson = await tableRes.json();
        const tableItems = (tableJson?.structuredData?.report ?? []) as StructuredItem[];
        if (tableItems.length) setItems(prev => [...prev, ...tableItems]);
      }
    } catch {}

    // try {
    //   const flowRes = await fetch('http://127.0.0.1:5000/find_attack_flow');
    //   if (flowRes.ok) {
    //     const flowJson = await flowRes.json();
    //     const flowItems = (flowJson?.structuredData?.report ?? []) as StructuredItem[];
    //     if (flowItems.length) setItems(prev => [...prev, ...flowItems]);
    //   }
    // } catch {}

    // Start streaming adversary attack pattern via Next.js proxy
    setIsLoadingAttack(true);
    const resAdversaryPattern = await fetch('/api/adversary_technique', { 
      method: 'GET'
    });
    if (!resAdversaryPattern.ok) {
      const errorText = await resAdversaryPattern.text().catch(() => 'Unknown error');
      throw new Error(`Failed to start attack pattern stream: ${resAdversaryPattern.status} ${errorText}`);
    }
    
    // Check if response is JSON (cached data) or stream
    const attackContentType = resAdversaryPattern.headers.get('content-type');
    if (attackContentType && attackContentType.includes('application/json')) {
      // Handle cached JSON response
      const jsonData = await resAdversaryPattern.json();
      if (jsonData.attackpatterns?.patterns) {
        setStreamingAttackPattern(jsonData.attackpatterns.patterns);
      }
      setIsLoadingAttack(false);
    } else {
      // Handle streaming response
      if (!resAdversaryPattern.body) {
        throw new Error('No response body from attack pattern endpoint');
      }
      
      const readerAdversaryPattern = resAdversaryPattern.body.getReader();
      const decAdversaryPattern = new TextDecoder();
      let watchdogAP: ReturnType<typeof setInterval> | undefined;
      try {
        let summaryAdversaryPattern = '';
        let lastChunkAtAP = Date.now();
        const stallMsAP = 180000; // 3 minutes inactivity watchdog
        watchdogAP = setInterval(() => {
          if (Date.now() - lastChunkAtAP > stallMsAP) {
            try { readerAdversaryPattern.cancel(); } catch {}
          }
        }, 10000);
        while (true) {
          const { value, done } = await readerAdversaryPattern.read();
          if (done) break;
          const chunk = decAdversaryPattern.decode(value, { stream: true });
          summaryAdversaryPattern += chunk;
          setStreamingAttackPattern(summaryAdversaryPattern);
          lastChunkAtAP = Date.now();
        }
      } finally {
        try { await readerAdversaryPattern.cancel(); } catch (e) {}
        try { if (watchdogAP) clearInterval(watchdogAP); } catch {}
        setIsLoadingAttack(false);
      }
    }

    // Call to create adversary profile via Next.js proxy
    try {
      const createProfileRes = await fetch('/api/generate_adversary_profile');
      if (createProfileRes.ok) {
        const profileJson = await createProfileRes.json();
        const profileTags = (profileJson?.tags ?? []) as Tag[];
        if (profileTags.length) setTags(profileTags);
        const profileReport = (profileJson?.structuredData?.report ?? []) as StructuredItem[];
        if (profileReport.length) setItems(prev => [...prev, ...profileReport]);
      }
    } catch {}

  } catch (e: any) {
      setError(e.message || 'An unexpected error occurred during processing.');
    } finally {
      setIsLoading(false);
    }
  };

  const finalReportData = reportData ? {
    ...reportData, 
    summary: { summary: streamingSummary || reportData.summary.summary },
    structuredData: { report: items },
    tags: tags,
  } : null;

  return (
    <main className="container mx-auto px-4 py-8 md:py-12">
      <header className="text-center mb-8 md:mb-12">
        <div className="flex items-center justify-center gap-3 mb-2">
          <BrainCircuit className="h-10 w-10 text-primary" />
          <h1 className="text-4xl md:text-5xl font-bold font-headline tracking-tighter">
            CTI Insight Extractor
          </h1>
        </div>
        <p className="text-lg md:text-xl text-muted-foreground max-w-2xl mx-auto">
          AI tool for Cyber Threat Intelligence analysis. Extracts tactics, techniques, and key insights from URLs or PDFs, delivering concise summaries mapped to MITRE ATT&CK.
        </p>
      </header>

      <div className="max-w-3xl mx-auto">
        <InputForm onSubmit={handleFormSubmit} isLoading={isLoading} />
      </div>

      <div className="mt-8 md:mt-12 max-w-5xl mx-auto">
        {isLoading && !reportData && (
          <div className="flex flex-col items-center justify-center gap-4 p-8 rounded-lg border-2 border-dashed">
            <Loader2 className="h-12 w-12 animate-spin text-primary" />
            <p className="text-muted-foreground font-medium text-lg">Analyzing content, please wait...</p>
          </div>
        )}
        {isLoading && reportData && (
          <div className="flex flex-col items-center justify-center gap-4 p-8 rounded-lg border-2 border-dashed">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
            <p className="text-muted-foreground font-medium">Generating AI analysis...</p>
            <p className="text-sm text-muted-foreground text-center">
              This may take 5-10 minutes for large documents. Please keep this page open.
            </p>
          </div>
        )}
        {error && (
          <Alert variant="destructive">
            <AlertTitle>Error</AlertTitle>
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}
        {finalReportData && (
          <ReportDisplay 
            data={finalReportData} 
            summaryText={streamingSummary || ''}
            attackPatternText={streamingAttackPattern || ''}
          />
        )}
      </div>
    </main>
  );
}
