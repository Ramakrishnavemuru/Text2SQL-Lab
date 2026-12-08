import * as React from 'react'
import { Slot } from '@radix-ui/react-slot'
import { cva, type VariantProps } from 'class-variance-authority'
import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

function cn(...values: ClassValue[]) { return twMerge(clsx(values)) }
const buttonVariants = cva('inline-flex items-center justify-center gap-2 cursor-pointer disabled:cursor-not-allowed', {
  variants: { variant: { primary: 'primary', outline: 'outline', ghost: '' } },
  defaultVariants: { variant: 'primary' },
})
export type ButtonProps = React.ComponentProps<'button'> & VariantProps<typeof buttonVariants> & {asChild?:boolean}
export function Button({asChild=false,variant,className,...props}:ButtonProps) {
  const Comp = asChild ? Slot : 'button'
  return <Comp className={cn(buttonVariants({variant}),className)} {...props}/>
}
