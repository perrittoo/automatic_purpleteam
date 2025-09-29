'use client';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { FileUp, Link, Loader2 } from 'lucide-react';

interface InputFormProps {
  onSubmit: (formData: FormData) => void;
  isLoading: boolean;
}

export function InputForm({ onSubmit, isLoading }: InputFormProps) {
  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    onSubmit(formData);
  };

  return (
    <Card className="shadow-lg border-2 border-border/60">
      <CardHeader>
        <CardTitle className="font-headline text-2xl">Start Your Analysis</CardTitle>
        <CardDescription>Enter a URL or upload a document to begin.</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit}>
          <Tabs defaultValue="url" className="w-full">
            <TabsList className="grid w-full grid-cols-2">
              <TabsTrigger value="url">
                <Link className="mr-2 h-4 w-4" />
                From URL
              </TabsTrigger>
              <TabsTrigger value="pdf">
                <FileUp className="mr-2 h-4 w-4" />
                Upload PDF
              </TabsTrigger>
            </TabsList>
            <TabsContent value="url" className="mt-4">
              <div className="space-y-2">
                <Input
                  name="url"
                  type="url"
                  placeholder="https://example.com/article"
                  disabled={isLoading}
                  defaultValue="https://example.com"
                />
              </div>
            </TabsContent>
            <TabsContent value="pdf" className="mt-4">
               <div className="space-y-2">
                <Input name="file" type="file" disabled={isLoading} />
              </div>
            </TabsContent>
          </Tabs>
          <Button type="submit" className="w-full mt-6" disabled={isLoading}>
            {isLoading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Processing...
              </>
            ) : (
              'Generate Report'
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
