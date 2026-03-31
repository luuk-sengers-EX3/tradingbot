import { useState, useEffect, useRef } from 'react';
import { apiGet } from '@/lib/api';

interface PairComboboxProps {
  value: string;
  onChange: (pair: string) => void;
  placeholder?: string;
}

export function PairCombobox({ value, onChange, placeholder = 'Search pair...' }: PairComboboxProps) {
  const [pairs, setPairs] = useState<string[]>([]);
  const [search, setSearch] = useState('');
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    apiGet<string[]>('/market/pairs')
      .then(setPairs)
      .catch(() => {
        // Fall back to an empty list — user can still type a pair manually
        setPairs([]);
      });
  }, []);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
        setSearch('');
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const filtered = pairs.filter((p) =>
    p.toLowerCase().includes(search.toLowerCase())
  );

  // When the dropdown is closed, show the selected value; when open, show search text
  const inputDisplayValue = open ? search : value;

  function handleSelect(pair: string) {
    onChange(pair);
    setSearch('');
    setOpen(false);
  }

  function handleInputChange(e: React.ChangeEvent<HTMLInputElement>) {
    setSearch(e.target.value);
  }

  function handleFocus() {
    setSearch('');
    setOpen(true);
  }

  return (
    <div ref={containerRef} className="relative w-full">
      <input
        type="text"
        value={inputDisplayValue}
        onChange={handleInputChange}
        onFocus={handleFocus}
        placeholder={placeholder}
        className="w-full rounded-full bg-[#2D2D2D] px-4 py-2 text-sm text-white placeholder:text-[#777777] outline-none ring-1 ring-transparent focus:ring-[#00D4AA] transition-colors"
      />
      {open && filtered.length > 0 && (
        <ul className="absolute left-0 top-full z-50 mt-1 max-h-56 w-full overflow-y-auto rounded-2xl bg-[#2D2D2D] py-1 shadow-lg">
          {filtered.map((pair) => (
            <li
              key={pair}
              onMouseDown={(e) => {
                // Prevent the input's blur from firing before the click registers
                e.preventDefault();
                handleSelect(pair);
              }}
              className={`cursor-pointer px-4 py-2 text-sm transition-colors hover:bg-[#3D3D3D] ${
                pair === value ? 'text-[#00D4AA]' : 'text-white'
              }`}
            >
              {pair}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
