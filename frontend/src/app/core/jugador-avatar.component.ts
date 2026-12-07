import { Component, input, signal } from '@angular/core';

@Component({
  selector: '[appJugadorAvatar]',
  standalone: true,
  host: {'aria-hidden': 'true'},
  template: `
    {{ iniciales() }}
    @if (foto(); as url) {
      @if (url !== fotoFallida()) {
        <img [src]="url" alt="" [attr.loading]="carga()" decoding="async" (error)="fotoFallida.set(url)">
      }
    }
  `,
  styles: [`
    :host { position: relative; overflow: hidden; flex-shrink: 0; }
    img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; background: inherit; }
  `],
})
export class JugadorAvatarComponent {
  readonly iniciales = input.required<string>({alias: 'appJugadorAvatar'});
  readonly foto = input<string | null>();
  readonly carga = input<'lazy' | 'eager'>('lazy');
  readonly fotoFallida = signal<string | null>(null);
}
