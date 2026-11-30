import { Component } from '@angular/core';

@Component({
  selector: 'app-sponsors',
  standalone: true,
  template: `
    <section class="sponsors" aria-labelledby="sponsors-title">
        <h2 id="sponsors-title">Auspiciadores</h2>
        <div class="carousel" tabindex="0" aria-label="Logos de los auspiciadores">
          <div class="track">
          @for (copia of [false, true]; track copia) {
            <ul [class.duplicate]="copia" [attr.aria-hidden]="copia ? 'true' : null">
              @for (logo of auspiciadores; track logo.archivo) {
              <li>
                <div class="logo">
                  <img [src]="'/auspiciadores/' + logo.archivo + '.png'" [alt]="logo.nombre"
                       [style.width.%]="logo.ancho" [style.transform]="logo.centro"
                       loading="lazy" decoding="async">
                </div>
              </li>
              }
            </ul>
          }
          </div>
        </div>
    </section>
  `,
  styles: `
    .sponsors { padding: clamp(2rem, 4vw, 3.5rem) 0; background: var(--navy); color: #fff; text-align: center; }
    h2 { margin: 0 0 1.35rem; text-align: center; font-size: clamp(1.25rem, 2.5vw, 1.65rem); font-weight: 850; }
    .carousel { overflow: hidden; }
    .track { display: flex; width: max-content; animation: sponsors-scroll 30s linear infinite; }
    @keyframes sponsors-scroll { to { transform: translateX(-50%); } }
    ul { display: flex; flex: none; margin: 0; padding: .35rem 0; list-style: none; }
    li { width: max(132px, calc(100vw / 6)); display: grid; place-items: center; padding: 0 .75rem; }
    .logo { position: relative; width: min(100%, clamp(112px, 11vw, 180px)); aspect-ratio: 1; overflow: hidden; border-radius: 50%; }
    img { position: absolute; max-width: none; height: auto; top: 50%; left: 50%; }
    .carousel:focus-visible { outline: 2px solid #fff; outline-offset: -2px; }
    @media (prefers-reduced-motion: reduce) {
      .carousel { overflow-x: auto; }
      .track { animation: none; }
      .duplicate { display: none; }
    }
  `,
})
export class SponsorsComponent {
  // El centrado y la escala siguen el círculo de cada imagen original.
  readonly auspiciadores = [
    {archivo: 'soler', nombre: 'Soler Curicó', ancho: 116, centro: 'translate(-49.6%, -49.8%)'},
    {archivo: 'caiquen', nombre: 'Caiquen Restaurante', ancho: 111, centro: 'translate(-50%, -49.8%)'},
    {archivo: 'casa-rural', nombre: 'Casa Rural Curicó', ancho: 110, centro: 'translate(-50.6%, -50.2%)'},
    {archivo: 'vive-tenis', nombre: 'Vive Tenis', ancho: 119, centro: 'translate(-49.1%, -50%)'},
    {archivo: 'corvalan', nombre: 'Gastón y Cristian Corvalán Asociados Propiedades', ancho: 115, centro: 'translate(-50.2%, -51.6%)'},
    {archivo: 'ruil', nombre: 'Cerveza Ruil', ancho: 107, centro: 'translate(-49.9%, -49.7%)'},
  ];

}
