"use client";

import { useRef } from "react";
import Link from "next/link";
import { NavigationMenuItem, NavigationMenuLink, navigationMenuTriggerStyle } from "@/components/ui/navigation-menu";
import type { AnimatedIconHandle } from "../icons/lucide-animated/AnimatedIconHandle";
import { cn } from "@/lib/utils";

type IconComponent = React.ForwardRefExoticComponent<
    React.RefAttributes<AnimatedIconHandle> & {
        size?: number;
        className?: string;
    }
>;

export function NavigationMenuItemWithIcon({
    href,
    text,
    Icon,
    iconSize = 16,
}: {
    href: string;
    text: string;
    Icon: IconComponent;
    iconSize?: number;
}) {
    const iconRef = useRef<AnimatedIconHandle>(null);

    return (
        <NavigationMenuItem
            onMouseEnter={() => iconRef.current?.startAnimation()}
            onMouseLeave={() => iconRef.current?.stopAnimation()}
        >
            <NavigationMenuLink className={cn(navigationMenuTriggerStyle(), "gap-2.5 px-3 py-2 h-auto hover:bg-main-foreground hover:text-main items-center")} asChild>
                <Link href={href}>
                    <Icon ref={iconRef} size={iconSize} />
                    <span>{text}</span>
                </Link>
            </NavigationMenuLink>
        </NavigationMenuItem>
    );
}
