declare module 'epubjs' {
  export type EpubNavigationItem = {
    label: string
    href: string
    subitems?: EpubNavigationItem[]
  }

  export type EpubLocation = {
    start: {
      cfi: string
      displayed: { page: number; total: number }
      percentage: number
    }
    atStart: boolean
    atEnd: boolean
  }

  export type EpubContents = {
    window: Window
  }

  export type EpubRendition = {
    attachTo: (element: HTMLElement) => Promise<void>
    display: (target?: string | number) => Promise<unknown>
    next: () => Promise<unknown>
    prev: () => Promise<unknown>
    currentLocation: () => EpubLocation
    on: (event: string, callback: (location: EpubLocation | string, contents?: EpubContents) => void) => void
    themes: {
      default: (styles: Record<string, Record<string, string>>) => void
    }
    destroy: () => void
  }

  export type EpubBook = {
    ready: Promise<unknown>
    manifest: unknown
    navigation: { toc: EpubNavigationItem[] }
    destroy: () => void
  }

  export type EpubEngine = {
    open: (input: ArrayBuffer | Uint8Array) => Promise<EpubBook>
    destroy: () => void
  }

  type EpubLibrary = {
    (): Promise<EpubEngine>
    Rendition: new (
      manifest: unknown,
      options?: {
        width?: string
        height?: string
        flow?: string
        spread?: string
        allowScriptedContent?: boolean
        manager?: unknown
        view?: unknown
      },
    ) => EpubRendition
    ViewManagers: Record<string, unknown>
    Views: Record<string, unknown>
  }

  const ePub: EpubLibrary
  export default ePub
}
