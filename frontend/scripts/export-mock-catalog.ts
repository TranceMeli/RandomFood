// Exportiert die Mock-Daten als JSON für den Django-Seed-Befehl.
// Aufruf: node scripts/export-mock-catalog.ts
// So bleiben Frontend-Tests (Mock) und Backend-Seed (DB) inhaltlich identisch.
import { writeFileSync } from 'node:fs'
import { cuisines } from '../src/data/mock/cuisines.ts'
import { dishes } from '../src/data/mock/dishes.ts'
import { restaurants } from '../src/data/mock/restaurants.ts'

const target = new URL('../../backend/catalog/fixtures/demo_catalog.json', import.meta.url)
writeFileSync(target, JSON.stringify({ cuisines, restaurants, dishes }, null, 2) + '\n', 'utf8')
console.log(`Exportiert: ${cuisines.length} Küchen, ${restaurants.length} Restaurants, ${dishes.length} Gerichte`)
