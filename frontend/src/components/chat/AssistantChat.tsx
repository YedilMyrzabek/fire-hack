"use client"

import { useChat, type Message } from 'ai/react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ScrollArea } from '@/components/ui/scroll-area';
import { SendIcon } from 'lucide-react';
import { AiAssistantIcon } from '../icons/lucide-animated/AiAssistant';

export function AssistantChat() {
    const { messages, input, handleInputChange, handleSubmit, isLoading } = useChat({
        // We'll point this to our real API route later
        api: '/api/chat',
    });

    return (
        <div className="flex flex-col h-full bg-background rounded-base border-2 border-border shadow-shadow overflow-hidden">
            {/* Header */}
            <div className="flex items-center gap-2 p-4 bg-main border-b-2 border-border">
                <AiAssistantIcon size={24} className="text-main-foreground" />
                <h3 className="font-heading text-lg text-main-foreground">AI Assistant</h3>
            </div>

            {/* Messages Area */}
            <ScrollArea className="flex-1 p-4">
                {messages.length === 0 ? (
                    <div className="h-full flex flex-col items-center justify-center text-zinc-500 gap-4 mt-8">
                        <span className="text-sm">Ask me about ticket distribution or analytics.</span>
                    </div>
                ) : (
                    <div className="flex flex-col gap-4">
                        {messages.map((m: Message) => (
                            <div
                                key={m.id}
                                className={`flex w-max max-w-[80%] flex-col gap-2 rounded-base px-4 py-2 text-sm border-2 border-border ${m.role === 'user'
                                    ? 'ml-auto bg-main text-main-foreground'
                                    : 'bg-secondary-background text-foreground'
                                    }`}
                            >
                                {m.content}
                            </div>
                        ))}
                        {isLoading && (
                            <div className="flex w-max max-w-[80%] flex-col gap-2 rounded-base px-4 py-2 text-sm border-2 border-border bg-secondary-background text-foreground">
                                <span className="animate-pulse">Thinking...</span>
                            </div>
                        )}
                    </div>
                )}
            </ScrollArea>

            {/* Input Area */}
            <div className="p-4 bg-background border-t-2 border-border">
                <form onSubmit={handleSubmit} className="flex gap-2">
                    <Input
                        value={input}
                        onChange={handleInputChange}
                        placeholder="E.g., Compare complaint rates between Almaty and Astana offices"
                        className="flex-1"
                    />
                    <Button type="submit" disabled={isLoading || !(input || '').trim()} size="icon">
                        <SendIcon className="h-4 w-4" />
                    </Button>
                </form>
            </div>
        </div>
    );
}
