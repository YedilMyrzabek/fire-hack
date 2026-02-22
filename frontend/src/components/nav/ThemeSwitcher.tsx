"use client"

import * as React from "react"
import { Moon, Sun } from "lucide-react"
import { useTheme } from "next-themes"

import {
    NavigationMenuItem,
    NavigationMenuTrigger,
    NavigationMenuContent,
    NavigationMenuLink,
} from "@/components/ui/navigation-menu"

export function ThemeSwitcher() {
    const { setTheme } = useTheme()

    return (
        <NavigationMenuItem>
            <NavigationMenuTrigger className="gap-2.5 px-3 py-2 h-auto items-start rounded-none border-y-0 border-r-0 border-l">
                <Sun className="h-[1.2rem] w-[1.2rem] transition-all hidden dark:block" />
                <Moon className="h-[1.2rem] w-[1.2rem] transition-all dark:hidden" />
                <span className="sr-only">Toggle theme</span>
            </NavigationMenuTrigger>
            <NavigationMenuContent>
                <div className="flex flex-col w-[120px] p-1">
                    <NavigationMenuLink
                        asChild
                        onClick={() => setTheme("light")}
                        className="w-full cursor-pointer hover:bg-main-foreground hover:text-main px-3 py-2 rounded-base text-sm font-heading"
                    >
                        <span>Light</span>
                    </NavigationMenuLink>
                    <NavigationMenuLink
                        asChild
                        onClick={() => setTheme("dark")}
                        className="w-full cursor-pointer hover:bg-main-foreground hover:text-main px-3 py-2 rounded-base text-sm font-heading"
                    >
                        <span>Dark</span>
                    </NavigationMenuLink>
                    <NavigationMenuLink
                        asChild
                        onClick={() => setTheme("system")}
                        className="w-full cursor-pointer hover:bg-main-foreground hover:text-main px-3 py-2 rounded-base text-sm font-heading"
                    >
                        <span>System</span>
                    </NavigationMenuLink>
                </div>
            </NavigationMenuContent>
        </NavigationMenuItem>
    )
}
