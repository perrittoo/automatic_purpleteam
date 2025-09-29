
export type SummarizeContentOutput = {
  summary: string;
};

export type AttackPatternContentOutput = {
  patterns: string;
};

export type GenerateTagsOutput = {
  id: string;
  techniqueName: string;
  tactic: string;
  description: string;
  name: string;
  techniqueId: string;
  command: string;
}[];

export type StructureDataOutput = {
  report: {
    type: 'text' | 'image' | 'table';
    content: string;
    message?: string;
  }[];
};

export type ReportData = {
  summary: SummarizeContentOutput;
  attackpatterns: AttackPatternContentOutput;
  tags: GenerateTagsOutput;
  structuredData: StructureDataOutput;
};

export type Tag = GenerateTagsOutput[0];
export type StructuredItem = StructureDataOutput['report'][0];
