interface TabItem {
  id: string;
  label: string;
}

interface TabsProps {
  items: TabItem[];
  activeId: string;
  onChange: (id: string) => void;
}

export function Tabs({ items, activeId, onChange }: TabsProps) {
  return (
    <div
      role="tablist"
      aria-label="Label sections"
      className="flex flex-wrap items-center gap-sm"
    >
      {items.map((item) => {
        const isActive = item.id === activeId;
        return (
          <button
            key={item.id}
            role="tab"
            aria-selected={isActive}
            type="button"
            onClick={() => onChange(item.id)}
            className={`min-h-[44px] rounded-pill px-lg py-sm text-body-sm-strong transition-colors ${
              isActive
                ? "bg-primary text-on-primary"
                : "bg-canvas-soft text-ink hover:bg-surface-pressed"
            }`}
          >
            {item.label}
          </button>
        );
      })}
    </div>
  );
}
