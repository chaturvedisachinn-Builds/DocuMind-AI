import { Link, type LinkProps } from 'react-router-dom'; import type { ButtonHTMLAttributes } from 'react'; import { cn } from '../../lib/cn'
type V = 'primary' | 'secondary' | 'ghost' | 'danger'
export function Button({ variant = 'secondary', className, ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: V }) {
  return <button type="button" className={cn(`btn-${variant}`, className)} {...p} />
}
export function ButtonLink({ variant = 'primary', className, ...p }: LinkProps & { variant?: V }) {
  return <Link className={cn(`btn-${variant}`, className)} {...p} />
}
