"use client";

import * as React from "react";
import { cn } from "@/lib/utils";

interface SliderProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
}

const Slider = React.forwardRef<HTMLInputElement, SliderProps>(
  ({ className, label, ...props }, ref) => (
    <div className="w-full">
      {label && <label className="text-sm text-muted-foreground mb-1 block">{label}</label>}
      <input
        type="range"
        ref={ref}
        className={cn(
          "w-full h-2 rounded-lg appearance-none cursor-pointer bg-muted accent-primary",
          className
        )}
        {...props}
      />
    </div>
  )
);
Slider.displayName = "Slider";

export { Slider };
