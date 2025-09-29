'use client';

import { useState, useMemo, useEffect, useRef } from 'react';
import Image from 'next/image';
import {
  DndContext,
  closestCenter,
  PointerSensor,
  useSensor,
  useSensors,
  DragEndEvent,
} from '@dnd-kit/core';
import {
  arrayMove,
  SortableContext,
  useSortable,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';

import { FileText, ImageIcon, Table, Lightbulb, Plus, X, GripVertical, Save, Download } from 'lucide-react';
import type { ReportData, Tag, StructuredItem } from '@/lib/types';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion"
import { Table as UiTable, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { saveAtomicOrderingAction } from '@/app/actions';
import { useToast } from "@/hooks/use-toast";
import { Badge } from '@/components/ui/badge';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const iconMap = {
  text: <FileText className="h-5 w-5 text-muted-foreground" />,
  image: <ImageIcon className="h-5 w-5 text-muted-foreground" />,
  table: <Table className="h-5 w-5 text-muted-foreground" />,
};

const TableCard = ({ content, dataType }: { content: string, dataType?: string }) => {
  try {
    const data = JSON.parse(content);
    const table_type = dataType ?? data.data_type;
    console.log(data);
    if (table_type === 'pdf') {
      const keys = Object.keys(data);
      if (keys.length === 0) return null;
        return (
          <div className="overflow-x-auto">
            <UiTable>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Values</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {Object.entries(data).map(([key, values]) => (
                  <TableRow key={key}>
                    <TableCell className="font-medium">{key}</TableCell>
                    <TableCell>
                      {(values as string[]).map((value, index) => (
                        <div key={index}>{value}</div>
                      ))}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </UiTable>
          </div>
        );
      
    } else {
      const headers = Object.keys(data);
      const numRows = data[headers[0]].length;
      const rows = Array.from({ length: numRows }, (_, i) => 
        headers.map(header => data[header][i])
      );

      return (
        <div className="overflow-x-auto">
          <UiTable>
            <TableHeader>
              <TableRow>
                {headers.map((header, index) => (
                  <TableHead key={index}>{header}</TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((row, rowIndex) => (
                <TableRow key={rowIndex}>
                  {row.map((cell, cellIndex) => (
                    <TableCell key={cellIndex}>{cell}</TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </UiTable>
        </div>
      );
    }
  } catch (e) {
    const rows = content.trim().split('\n');
    if (rows.length === 0) return null;

    const headers = rows[0].split(',');
    const body = rows.slice(1).map(row => row.split(','));

    return (
      <div className="overflow-x-auto">
        <UiTable>
          <TableHeader>
            <TableRow>
              {headers.map((header, index) => (
                <TableHead key={index}>{header}</TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {body.map((row, rowIndex) => (
              <TableRow key={rowIndex}>
                {row.map((cell, cellIndex) => (
                  <TableCell key={cellIndex}>{cell}</TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </UiTable>
      </div>
    );
  }
};

const ReportItemCard = ({ item }: { item: StructuredItem }) => (
  <Card className="shadow-md hover:shadow-lg transition-shadow duration-300">
    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
      <CardTitle className="text-lg font-medium capitalize font-headline">{item.type}</CardTitle>
      {iconMap[item.type]}
    </CardHeader>
    <CardContent>
      {item.message && <p className="text-sm text-muted-foreground mb-4 italic">"{item.message}"</p>}
      {item.type === 'text' && (
        <div className="prose prose-sm max-w-none text-foreground dark:prose-invert">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {item.content}
          </ReactMarkdown>
        </div>
      )}
            {item.type === 'image' && (
        <div className="w-full overflow-hidden rounded-md border">
          <img
            src={item.content}
            alt={item.message || 'Report Image'}
            className="w-full h-auto object-contain"
          />
        </div>
      )}
  {item.type === 'table' && <TableCard content={item.content} dataType={(item as any).data_type} />}
    </CardContent>
  </Card>
);

const SortableTagItem = ({ tag, onDelete }: { tag: Tag, onDelete: (id: string) => void }) => {
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: tag.id });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    zIndex: isDragging ? 10 : 'auto',
  };

  return (
    <div
      ref={setNodeRef}
      style={style}
      className={`rounded-md border bg-card ${isDragging ? 'shadow-lg' : ''}`}
    >
      <AccordionItem value={tag.id} className="border-b-0">
        <div className="flex items-center justify-between w-full">
            <div className="flex items-center flex-1">
                <div {...attributes} {...listeners} className="p-4 cursor-grab touch-none">
                    <GripVertical className="h-5 w-5 text-muted-foreground" />
                </div>
                <AccordionTrigger className="flex-1 py-4 text-base font-medium pr-2" hideIcon>
                   <div className="flex flex-col text-left">
                     <span className="font-semibold">{tag.techniqueName}</span>
                     <span className="text-sm text-muted-foreground font-normal">{tag.tactic}</span>
                   </div>
                </AccordionTrigger>
            </div>
            <Button variant="ghost" size="icon" className="mr-2 shrink-0" onClick={() => onDelete(tag.id)}>
                <X className="h-4 w-4" />
            </Button>
        </div>
        <AccordionContent className="px-6 pb-4">
            <div className="space-y-3">
                <p className="text-sm">{tag.description}</p>
                <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                        <p className="font-semibold">Name</p>
                        <p>{tag.name}</p>
                    </div>
                    <div>
                        <p className="font-semibold">Technique ID</p>
                        <Badge variant="secondary">{tag.techniqueId}</Badge>
                    </div>
                </div>
                <div>
                  <p className="font-semibold">Command</p>
                  <pre className="mt-1 bg-muted p-2 rounded-md text-sm font-mono text-muted-foreground overflow-x-auto">
                    <code>{tag.command}</code>
                  </pre>
                </div>
            </div>
        </AccordionContent>
      </AccordionItem>
    </div>
  );
};


const InteractiveTags = ({ initialTags }: { initialTags: Tag[] }) => {
  const [tags, setTags] = useState(initialTags);
  useEffect(() => {
    setTags(initialTags);
  }, [initialTags]);
  const { toast } = useToast();
  const tagIds = useMemo(() => tags.map(tag => tag.id), [tags]);
  const sensors = useSensors(useSensor(PointerSensor));


  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (active.id !== over?.id) {
      setTags((items) => {
        const oldIndex = tagIds.indexOf(active.id as string);
        const newIndex = tagIds.indexOf(over!.id as string);
        return arrayMove(items, oldIndex, newIndex);
      });
    }
  };

  const handleDeleteTag = (id: string) => {
    setTags(tags.filter(tag => tag.id !== id));
  };
  
  const handleAddTag = () => {
    const newTag: Tag = {
      id: `tag-${Date.now()}`,
      techniqueName: 'New Tag',
      tactic: 'A brief summary of the new tag.',
      description: 'This is a longer, more detailed description for the newly created tag. You can edit this content.',
      name: "1-min sleep",
      techniqueId: 'T1234',
      command: 'new-command --param value',
    };
    setTags([...tags, newTag]);
  };

  const handleChanges = async (action: 'save' | 'download') => {
    try {
      // atomic_ordering chỉ gồm id (dùng cho save)
      const atomic_ordering = tags.map(tag => tag.id);

      const result = await saveAtomicOrderingAction(
        atomic_ordering,
        action,
      );

      if (action === 'download' && (result as any).success && 'fileBase64' in (result as any)) {
        const r = result as any;
        const binary = atob(r.fileBase64);
        const bytes = new Uint8Array(binary.length);
        for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
        const blob = new Blob([bytes], { type: r.contentType || 'application/json' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = r.fileName || `adversary-profile-${new Date().toISOString().split('T')[0]}.json`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
      }

    } catch (error) {
      toast({
        variant: "destructive",
        title: "Error",
        description: "Failed to save profile. Please try again.",
      });
    }
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <div>
          <CardTitle className="font-headline">Adversary Profile</CardTitle>
          <CardDescription>Click to expand, drag to reorder, or manage tags.</CardDescription>
        </div>
        <div className="flex items-center gap-2">
           <Button variant="outline" size="icon" onClick={handleAddTag}>
            <Plus className="h-4 w-4" />
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <DndContext
          sensors={sensors}
          collisionDetection={closestCenter}
          onDragEnd={handleDragEnd}
        >
          <SortableContext items={tagIds} strategy={verticalListSortingStrategy}>
            <Accordion type="multiple" className="w-full space-y-2">
              {tags.map((tag) => (
                <SortableTagItem key={tag.id} tag={tag} onDelete={handleDeleteTag} />
              ))}
            </Accordion>
          </SortableContext>
        </DndContext>
        
        {/* Action buttons at the bottom */}
        <div className="flex items-center justify-center gap-4 mt-6 pt-4 border-t">
          <Button variant="outline" size="sm" onClick={() => handleChanges('download')}>
            <Download className="mr-2 h-4 w-4"/>
            Download Profile
          </Button>
          <Button size="sm" onClick={() => handleChanges('save')}>
            <Save className="mr-2 h-4 w-4"/>
            Submit Profile
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};


export function ReportDisplay({ data, summaryText, attackPatternText}: { data: ReportData, summaryText: string, attackPatternText: string }) {

  return (
    <div className="space-y-8">
      <Card className="shadow-xl border-2 border-primary/20 bg-gradient-to-br from-card to-secondary">
        <CardHeader>
          <div className="flex items-center gap-3 mb-2">
            <Lightbulb className="h-7 w-7 text-primary" />
            <CardTitle className="text-2xl font-headline">Executive Summary</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="prose prose-sm max-w-none text-foreground dark:prose-invert">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {summaryText || data.summary.summary}
            </ReactMarkdown>
          </div>
        </CardContent>
      </Card>

      <div className="space-y-6">
        <h2 className="text-3xl font-bold text-center font-headline">Detailed Report</h2>
        {data.structuredData.report.map((item, index) => (
          <ReportItemCard key={index} item={item} />
        ))}
      </div>
      

      <Card className="shadow-xl border-2 border-primary/20 bg-gradient-to-br from-card to-secondary">
        <CardHeader>
          <div className="flex items-center gap-3 mb-2">
            <Lightbulb className="h-7 w-7 text-primary" />
            <CardTitle className="text-2xl font-headline">Attack Pattern</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <div className="prose prose-sm max-w-none text-foreground dark:prose-invert">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {attackPatternText}
            </ReactMarkdown>
          </div>
        </CardContent>
      </Card>
      <div className="pt-4">
        <InteractiveTags initialTags={data.tags} />
      </div>
    </div>
  );
}
