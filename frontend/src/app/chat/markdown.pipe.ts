import { Pipe, PipeTransform } from '@angular/core';
import { marked } from 'marked';
import DOMPurify from 'dompurify';

@Pipe({
  name: 'markdown',
  standalone: true
})
export class MarkdownPipe implements PipeTransform {
  transform(value: string): string {
    if (!value) return '';
    // Parse markdown to HTML using marked
    const parsedHtml = marked.parse(value) as string;
    // Sanitize the HTML
    return DOMPurify.sanitize(parsedHtml);
  }
}
