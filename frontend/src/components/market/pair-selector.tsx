import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { CANDLE_INTERVALS } from '@/lib/constants';
import { PairCombobox } from '@/components/shared/pair-combobox';

interface PairSelectorProps {
  pair: string;
  interval: number;
  onPairChange: (pair: string) => void;
  onIntervalChange: (interval: number) => void;
}

export function PairSelector({ pair, interval, onPairChange, onIntervalChange }: PairSelectorProps) {
  return (
    <div className="flex gap-3 items-center">
      <div className="w-40">
        <PairCombobox value={pair} onChange={onPairChange} placeholder="Search pair..." />
      </div>

      <Select value={String(interval)} onValueChange={(v) => onIntervalChange(Number(v))}>
        <SelectTrigger className="w-28">
          <SelectValue placeholder="Interval" />
        </SelectTrigger>
        <SelectContent>
          {CANDLE_INTERVALS.map((i) => (
            <SelectItem key={i} value={String(i)}>
              {i >= 60 ? `${i / 60}h` : `${i}m`}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
