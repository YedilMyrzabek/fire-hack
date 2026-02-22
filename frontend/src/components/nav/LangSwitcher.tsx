"use client"

import { useLocale } from "next-intl";
import { LanguagesIcon } from "../icons/lucide-animated/Languages";
import { startTransition, useMemo, useRef } from "react";
import { usePathname, useRouter } from "next/navigation";
import { AnimatedIconHandle } from "../icons/lucide-animated/AnimatedIconHandle";

import {
    NavigationMenuItem,
    NavigationMenuTrigger,
    NavigationMenuContent,
    NavigationMenuLink,
} from "@/components/ui/navigation-menu";

const LOCALES = ["en", "ru"] as const;
type AppLocale = (typeof LOCALES)[number];

const LOCALE_LABELS: Record<AppLocale, string> = {
    en: "English",
    ru: "Русский",
};

export default function LangSwitcher() {
    const locale = useLocale() as AppLocale;
    const otherLocales = useMemo(
        () => LOCALES.filter((l) => l !== locale),
        [locale]
    );
    const iconRef = useRef<AnimatedIconHandle>(null);

    const router = useRouter();
    const pathname = usePathname();

    function switchLocale(nextLocale: AppLocale) {
        const segments = pathname.split("/");
        segments[1] = nextLocale;

        startTransition(() => {
            router.replace(segments.join("/"));
            router.refresh();
        });
    }

    return (
        <NavigationMenuItem>
            <NavigationMenuTrigger
                className="gap-2.5 px-3 py-2 h-auto items-start rounded-none border-y-0 border-r-0 border-l"
                onMouseEnter={() => iconRef.current?.startAnimation()}
                onMouseLeave={() => iconRef.current?.stopAnimation()}
            >
                <LanguagesIcon size={16} ref={iconRef} />
                <span className="hidden sm:inline-block">{LOCALE_LABELS[locale]}</span>
            </NavigationMenuTrigger>
            <NavigationMenuContent>
                <div className="flex flex-col w-[120px] p-1">
                    {otherLocales.map((l) => (
                        <NavigationMenuLink
                            key={l}
                            asChild
                            onClick={() => switchLocale(l)}
                            className="w-full cursor-pointer hover:bg-main-foreground hover:text-main px-3 py-2 rounded-base text-sm font-heading"
                        >
                            <span>{LOCALE_LABELS[l]}</span>
                        </NavigationMenuLink>
                    ))}
                </div>
            </NavigationMenuContent>
        </NavigationMenuItem>
    );
}