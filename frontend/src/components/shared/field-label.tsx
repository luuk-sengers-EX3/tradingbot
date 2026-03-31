import { CircleHelp } from 'lucide-react';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

interface FieldLabelProps {
  label: string;
  helpText: string;
  htmlFor?: string;
}

export function FieldLabel({ label, helpText, htmlFor }: FieldLabelProps) {
  return (
    <div className="flex items-center gap-1.5">
      <label
        htmlFor={htmlFor}
        className="text-sm font-semibold text-[#777777]"
      >
        {label}
      </label>
      <TooltipProvider delayDuration={200}>
        <Tooltip>
          <TooltipTrigger asChild>
            <CircleHelp className="h-3.5 w-3.5 cursor-help text-[#3D3D3D] hover:text-[#FF6B35] transition-colors" />
          </TooltipTrigger>
          <TooltipContent
            side="top"
            className="max-w-[280px] rounded-2xl bg-[#2D2D2D] px-3 py-2 text-xs text-[#FFFFFF] border-0 shadow-lg"
          >
            {helpText}
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>
    </div>
  );
}
