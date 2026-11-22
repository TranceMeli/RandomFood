import type { AllergenId, CourseType, Dish, DishDiet, DishOption, OptionGroup } from '@/types'

type Row = [
  course: CourseType,
  name: string,
  price: number,
  diet: DishDiet,
  allergens: AllergenId[],
  description: string,
  flags?: { popular?: boolean; unavailable?: boolean; options?: DishOption[]; groups?: Omit<OptionGroup, 'id'>[] },
]

const slug = (text: string): string =>
  text
    .toLowerCase()
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '')

const toGroups = (flags: Row[6]): OptionGroup[] => {
  const groups: Omit<OptionGroup, 'id'>[] = [...(flags?.groups ?? [])]
  // Einfache Extras (ohne eigene Gruppe) werden zu einer optionalen Gruppe „Extras“ zusammengefasst.
  if (flags?.options?.length) {
    groups.push({ name: 'Extras', required: false, minSelect: 0, maxSelect: Math.min(flags.options.length, 3), options: flags.options })
  }
  return groups.map((g, i) => ({ ...g, id: String(i + 1) }))
}

const build = (restaurantId: string, rows: Row[]): Dish[] =>
  rows.map(([course, name, price, diet, allergens, description, flags]) => ({
    id: `${restaurantId}-${slug(name)}`,
    restaurantId,
    name,
    description,
    price,
    course,
    diet,
    allergens,
    allergenInfoComplete: true,
    available: !flags?.unavailable,
    popular: flags?.popular,
    optionGroups: toGroups(flags),
  }))

const opt = (id: string, name: string, price: number, isDefault = false): DishOption => ({ id, name, price, isDefault })

/** Pflichtgruppe (genau eine Option, mit Standardoption) bzw. optionale Mehrfachauswahl. */
const required = (name: string, options: DishOption[]): Omit<OptionGroup, 'id'> => ({
  name,
  required: true,
  minSelect: 1,
  maxSelect: 1,
  options,
})

// Allergenangaben sind Testdaten und dienen nur der Demonstration.
export const dishes: Dish[] = [
  ...build('bella-italia', [
    ['starter', 'Bruschetta al Pomodoro', 6.9, 'vegan', ['gluten'], 'Geröstetes Ciabatta mit Tomaten, Basilikum und Olivenöl.'],
    ['starter', 'Caprese', 8.5, 'vegetarian', ['milk'], 'Tomaten, Büffelmozzarella und frisches Basilikum.'],
    ['starter', 'Vitello Tonnato', 11.9, 'omnivore', ['fish', 'egg'], 'Dünn geschnittenes Kalbfleisch mit Thunfischcreme und Kapern.'],
    ['soup', 'Minestrone', 6.5, 'vegan', ['gluten', 'celery'], 'Italienische Gemüsesuppe mit Bohnen und Pasta.'],
    ['soup', 'Tortellini in Brodo', 7.9, 'omnivore', ['gluten', 'egg', 'milk', 'celery'], 'Gefüllte Tortellini in kräftiger Rinderbrühe.'],
    [
      'main', 'Pizza Margherita', 10.9, 'vegetarian', ['gluten', 'milk'],
      'Holzofenpizza mit San-Marzano-Tomaten, Mozzarella und Basilikum.',
      { popular: true, options: [opt('extra-cheese', 'Extra Käse', 1.5), opt('buffalo', 'Büffelmozzarella', 2.5)] },
    ],
    [
      'main', 'Pizza Salami', 11.9, 'omnivore', ['gluten', 'milk'], 'Holzofenpizza mit Salami, Tomaten und Mozzarella.',
      {
        groups: [required('Größe', [opt('klein-26-cm', 'Klein (26 cm)', 0, true), opt('gross-32-cm', 'Groß (32 cm)', 3)])],
        options: [opt('extra-cheese', 'Extra Käse', 1.5), opt('buffalo', 'Büffelmozzarella', 2.5)],
      },
    ],
    ['main', 'Spaghetti Bolognese', 12.9, 'omnivore', ['gluten', 'celery'], 'Spaghetti mit langsam geschmortem Rinderragù.', { popular: true }],
    ['main', 'Pasta Carbonara', 13.5, 'omnivore', ['gluten', 'egg', 'milk'], 'Rigatoni mit Guanciale, Eigelb und Pecorino.'],
    ['main', 'Lasagne', 13.9, 'omnivore', ['gluten', 'milk', 'egg', 'celery'], 'Hausgemachte Lasagne mit Ragù und Béchamel.'],
    ['main', 'Risotto ai Funghi', 14.5, 'vegetarian', ['milk', 'celery'], 'Cremiges Risotto mit Steinpilzen und Parmesan.'],
    ['main', 'Gnocchi al Pomodoro', 12.5, 'vegetarian', ['gluten', 'egg'], 'Kartoffelgnocchi in Tomatensauce mit Basilikum.'],
    ['main', 'Penne Arrabbiata', 10.9, 'vegan', ['gluten'], 'Penne in scharfer Tomatensauce mit Knoblauch.'],
    ['main', 'Saltimbocca alla Romana', 17.9, 'omnivore', ['gluten'], 'Kalbsschnitzel mit Salbei und Prosciutto.', { unavailable: true }],
    ['dessert', 'Tiramisù', 6.9, 'vegetarian', ['gluten', 'milk', 'egg'], 'Klassisches Tiramisù mit Mascarpone und Espresso.', { popular: true }],
    ['dessert', 'Panna Cotta', 6.5, 'vegetarian', ['milk'], 'Vanille-Panna-Cotta mit Beerenfruchtsauce.'],
    ['dessert', 'Gelato (3 Kugeln)', 5.9, 'vegetarian', ['milk'], 'Drei Kugeln Eis nach Wahl.'],
    ['dessert', 'Sorbetto al Limone', 5.5, 'vegan', [], 'Erfrischendes Zitronensorbet.'],
  ]),
  ...build('wok-and-roll', [
    ['starter', 'Gyoza (6 Stück)', 7.5, 'omnivore', ['gluten', 'soy'], 'Gebratene Teigtaschen mit Schweinefleisch und Ingwer.'],
    ['starter', 'Sommerrollen', 6.9, 'vegan', ['nuts', 'soy'], 'Reispapierrollen mit Gemüse und Erdnuss-Dip.'],
    ['starter', 'Edamame', 4.9, 'vegan', ['soy'], 'Gedämpfte Sojabohnen mit Meersalz.'],
    ['starter', 'Satay-Spieße', 8.9, 'omnivore', ['nuts', 'soy'], 'Hähnchenspieße mit Erdnusssauce.'],
    ['soup', 'Miso-Suppe', 4.9, 'omnivore', ['soy', 'fish'], 'Misobrühe mit Tofu, Wakame und Frühlingszwiebeln.'],
    ['soup', 'Tom Kha Gai', 7.9, 'omnivore', ['fish'], 'Thailändische Kokossuppe mit Hähnchen und Galgant.'],
    ['soup', 'Pho Bo', 9.9, 'omnivore', ['soy', 'celery'], 'Vietnamesische Rindernudelsuppe mit frischen Kräutern.'],
    ['main', 'Pad Thai', 13.5, 'omnivore', ['nuts', 'egg', 'soy', 'shellfish'], 'Gebratene Reisnudeln mit Garnelen, Ei und Erdnüssen.', { popular: true }],
    ['main', 'Ramen Shoyu', 14.9, 'omnivore', ['gluten', 'soy', 'egg'], 'Weizennudeln in Sojabrühe mit Chashu und Ei.', { popular: true }],
    ['main', 'Green Curry Gemüse', 12.9, 'vegan', ['soy'], 'Thai-Curry mit Kokosmilch, Bambus und Gemüse.'],
    ['main', 'Teriyaki-Hähnchen', 14.5, 'omnivore', ['soy', 'gluten', 'sesame'], 'Gegrilltes Hähnchen mit Teriyaki-Glasur und Reis.'],
    ['main', 'Mapo Tofu', 12.5, 'vegan', ['soy'], 'Scharfer Tofu in Szechuan-Sauce mit Reis.'],
    [
      'main', 'Bibimbap', 13.9, 'omnivore', ['soy', 'egg', 'sesame'], 'Koreanische Reisschale mit Rindfleisch, Gemüse und Spiegelei.',
      { options: [opt('extra-egg', 'Extra Ei', 1)] },
    ],
    ['main', 'Kung Pao Chicken', 14.2, 'omnivore', ['nuts', 'soy', 'gluten'], 'Hähnchen mit Erdnüssen und Chili.'],
    ['main', 'Gebratene Nudeln mit Gemüse', 10.9, 'vegetarian', ['gluten', 'soy', 'egg'], 'Wok-Nudeln mit Ei und knackigem Gemüse.'],
    ['dessert', 'Mango Sticky Rice', 6.5, 'vegan', [], 'Klebreis mit Mango und Kokosmilch.'],
    ['dessert', 'Matcha-Eis', 5.9, 'vegetarian', ['milk'], 'Japanisches Matcha-Eis.'],
    ['dessert', 'Frittierte Banane', 5.5, 'vegetarian', ['gluten', 'egg'], 'Banane im Backteig mit Honig.'],
  ]),
  ...build('el-camino', [
    ['starter', 'Guacamole mit Nachos', 7.9, 'vegan', [], 'Frisch zubereitete Guacamole mit Maischips.'],
    ['starter', 'Nachos con Queso', 8.5, 'vegetarian', ['milk'], 'Maischips mit Käsesauce und Jalapeños.'],
    ['starter', 'Elote', 5.9, 'vegetarian', ['milk', 'egg'], 'Gegrillter Maiskolben mit Crema und Queso Fresco.'],
    ['soup', 'Pozole Rojo', 9.5, 'omnivore', [], 'Maissuppe mit Schweinefleisch und roten Chilis.'],
    ['soup', 'Sopa de Tortilla', 7.5, 'vegetarian', ['milk'], 'Tomatensuppe mit Tortillastreifen und Käse.'],
    ['main', 'Tacos al Pastor', 12.9, 'omnivore', [], 'Drei Tacos mit marinierter Schweineschulter und Ananas.', { popular: true }],
    ['main', 'Burrito Bowl Veggie', 11.9, 'vegan', [], 'Reis, Bohnen, Mais, Salsa und Guacamole.'],
    ['main', 'Enchiladas Rojas', 13.5, 'omnivore', ['milk'], 'Gefüllte Maistortillas in roter Chilisauce.'],
    ['main', 'Fajitas Pollo', 15.9, 'omnivore', ['milk'], 'Hähnchen mit Paprika und Zwiebeln auf heißer Platte.'],
    ['main', 'Quesadilla Queso', 10.9, 'vegetarian', ['gluten', 'milk'], 'Weizentortilla mit geschmolzenem Käse.'],
    ['main', 'Chiles Rellenos', 13.9, 'vegetarian', ['milk', 'egg', 'gluten'], 'Gefüllte Poblano-Chilis im Eierteig.'],
    ['main', 'Tamales', 11.5, 'omnivore', [], 'Maisteigtaschen mit Hähnchenfüllung.'],
    ['dessert', 'Churros con Chocolate', 6.5, 'vegetarian', ['gluten', 'egg', 'milk'], 'Frittiertes Spritzgebäck mit Schokoladensauce.', { popular: true }],
    ['dessert', 'Tres Leches Cake', 6.9, 'vegetarian', ['gluten', 'egg', 'milk'], 'Biskuit in drei Milchsorten getränkt.'],
    ['dessert', 'Flan', 5.9, 'vegetarian', ['milk', 'egg'], 'Karamellpudding nach mexikanischer Art.'],
  ]),
  ...build('olive-garden-kitchen', [
    ['starter', 'Hummus mit Pita', 6.9, 'vegan', ['gluten', 'sesame'], 'Kichererbsenpüree mit Tahin, Olivenöl und warmem Fladenbrot.'],
    ['starter', 'Tzatziki mit Brot', 5.9, 'vegetarian', ['milk', 'gluten'], 'Joghurt-Gurken-Dip mit Knoblauch.'],
    ['starter', 'Falafel (5 Stück)', 7.5, 'vegan', ['sesame', 'gluten'], 'Knusprige Kichererbsenbällchen mit Tahin-Sauce.', { popular: true }],
    ['starter', 'Dolmades', 7.2, 'vegan', [], 'Gefüllte Weinblätter mit Reis und Kräutern.'],
    ['starter', 'Saganaki', 8.9, 'vegetarian', ['milk', 'gluten'], 'Gebratener Käse mit Zitrone.'],
    ['soup', 'Gazpacho', 6.5, 'vegan', ['gluten'], 'Kalte spanische Tomatensuppe.'],
    ['soup', 'Linsensuppe', 6.9, 'vegan', ['celery'], 'Orientalische rote Linsensuppe mit Zitrone.'],
    ['main', 'Moussaka', 14.9, 'omnivore', ['milk', 'gluten', 'egg'], 'Auberginen-Hackfleisch-Auflauf mit Béchamel.', { popular: true }],
    ['main', 'Souvlaki-Teller', 15.5, 'omnivore', ['gluten', 'milk'], 'Schweinespieße mit Pita, Tzatziki und Pommes.'],
    ['main', 'Spanakopita', 11.9, 'vegetarian', ['gluten', 'milk', 'egg'], 'Blätterteig mit Spinat und Feta.'],
    ['main', 'Paella Mixta', 17.9, 'omnivore', ['shellfish', 'fish'], 'Safranreis mit Meeresfrüchten und Hähnchen.'],
    ['main', 'Shakshuka', 11.5, 'vegetarian', ['egg'], 'Eier in würziger Tomaten-Paprika-Sauce.'],
    ['main', 'Gemüse-Tajine mit Couscous', 12.9, 'vegan', ['gluten'], 'Geschmortes Gemüse mit Couscous und Ras el-Hanout.'],
    ['main', 'Gyros-Pita', 11.9, 'omnivore', ['gluten', 'milk'], 'Gyros mit Tzatziki, Tomaten und Zwiebeln in der Pita.'],
    ['main', 'Gegrillter Fisch', 18.5, 'omnivore', ['fish'], 'Dorade vom Grill mit Zitronen-Olivenöl.'],
    ['main', 'Gemista', 11.5, 'vegan', [], 'Gefüllte Paprika und Tomaten mit Kräuterreis.'],
    ['dessert', 'Baklava', 5.5, 'vegetarian', ['gluten', 'nuts'], 'Blätterteig mit Nüssen und Honigsirup.', { popular: true }],
    ['dessert', 'Loukoumades', 5.9, 'vegetarian', ['gluten'], 'Griechische Hefekrapfen mit Honig.'],
    ['dessert', 'Kunafa', 6.5, 'vegetarian', ['gluten', 'milk', 'nuts'], 'Warmes Käsegebäck mit Pistazien und Sirup.'],
    ['dessert', 'Joghurt mit Honig', 5.2, 'vegetarian', ['milk', 'nuts'], 'Griechischer Joghurt mit Honig und Walnüssen.'],
  ]),
  ...build('spice-house', [
    ['starter', 'Samosa (2 Stück)', 5.9, 'vegan', ['gluten'], 'Teigtaschen mit Kartoffeln und Erbsen.', { popular: true }],
    ['starter', 'Pakora', 5.5, 'vegan', [], 'Gemüse im Kichererbsenteig frittiert.'],
    ['starter', 'Chicken Tikka', 8.9, 'omnivore', ['milk'], 'Joghurt-marinierte Hähnchenstücke aus dem Tandoor.'],
    ['starter', 'Papadum mit Chutneys', 4.5, 'vegan', [], 'Knuspriges Linsenfladenbrot mit drei Chutneys.'],
    ['soup', 'Mulligatawny', 6.9, 'omnivore', ['celery'], 'Würzige Currysuppe mit Hähnchen und Reis.'],
    ['soup', 'Tomato Shorba', 5.9, 'vegetarian', ['milk'], 'Gewürzte Tomatensuppe mit Sahne.'],
    [
      'main', 'Butter Chicken', 14.9, 'omnivore', ['milk', 'nuts'], 'Hähnchen in cremiger Tomaten-Butter-Sauce.',
      {
        popular: true,
        groups: [required('Schärfegrad', [opt('mild', 'Mild', 0, true), opt('mittel', 'Mittel', 0), opt('scharf', 'Scharf', 0)])],
        options: [opt('naan', 'Extra Naan', 2.5)],
      },
    ],
    ['main', 'Chicken Tikka Masala', 14.5, 'omnivore', ['milk', 'nuts'], 'Gegrilltes Hähnchen in würziger Masala-Sauce.'],
    ['main', 'Palak Paneer', 13.5, 'vegetarian', ['milk'], 'Frischkäse in Spinatsauce.'],
    ['main', 'Chana Masala', 11.9, 'vegan', [], 'Kichererbsen in würziger Tomatensauce.'],
    ['main', 'Dal Tadka', 10.9, 'vegan', [], 'Gelbe Linsen mit gerösteten Gewürzen.'],
    ['main', 'Lamm Rogan Josh', 16.9, 'omnivore', ['milk'], 'Geschmortes Lamm mit Kaschmiri-Chili.'],
    ['main', 'Gemüse-Biryani', 12.9, 'vegetarian', ['milk', 'nuts'], 'Basmatireis mit Gemüse und Gewürzen.'],
    ['main', 'Lamm Vindaloo', 16.5, 'omnivore', [], 'Scharfes Lammcurry mit Kartoffeln.'],
    ['main', 'Paneer Butter Masala', 13.9, 'vegetarian', ['milk', 'nuts'], 'Paneer in cremiger Tomatensauce.'],
    ['dessert', 'Gulab Jamun', 5.5, 'vegetarian', ['milk', 'gluten', 'nuts'], 'Milchbällchen in Rosen-Sirup.'],
    ['dessert', 'Kulfi', 5.9, 'vegetarian', ['milk', 'nuts'], 'Indisches Eis mit Pistazien und Kardamom.'],
    ['dessert', 'Mango Lassi', 4.9, 'vegetarian', ['milk'], 'Joghurtgetränk mit Mango.'],
  ]),
  ...build('zur-linde', [
    ['starter', 'Brezel mit Obatzda', 6.9, 'vegetarian', ['gluten', 'milk'], 'Laugenbrezel mit würzigem Käseaufstrich.'],
    ['starter', 'Kartoffelsalat', 5.5, 'vegetarian', ['egg', 'celery'], 'Schwäbischer Kartoffelsalat mit Brühe und Gurke.'],
    ['starter', 'Flammkuchen', 8.9, 'omnivore', ['gluten', 'milk'], 'Dünner Teig mit Schmand, Speck und Zwiebeln.'],
    ['starter', 'Feldsalat mit Speck', 8.5, 'omnivore', [], 'Feldsalat mit Speckwürfeln und Kürbiskernen.'],
    ['soup', 'Kartoffelsuppe', 6.5, 'omnivore', ['celery', 'milk'], 'Cremige Kartoffelsuppe mit Würstchen.'],
    ['soup', 'Maultaschen in Brühe', 7.9, 'omnivore', ['gluten', 'egg', 'celery'], 'Schwäbische Maultaschen in klarer Brühe.'],
    ['main', 'Schweineschnitzel', 15.9, 'omnivore', ['gluten', 'egg'], 'Paniertes Schnitzel mit Bratkartoffeln.', { popular: true }],
    ['main', 'Currywurst mit Pommes', 10.9, 'omnivore', ['celery'], 'Bratwurst mit Currysauce und Pommes.', { popular: true }],
    ['main', 'Rouladen', 17.5, 'omnivore', ['celery', 'gluten'], 'Rinderrouladen mit Rotkohl und Klößen.'],
    ['main', 'Königsberger Klopse', 14.5, 'omnivore', ['gluten', 'egg', 'fish', 'milk'], 'Fleischklöße in Kapernsauce mit Kartoffeln.'],
    ['main', 'Käsespätzle', 12.9, 'vegetarian', ['gluten', 'egg', 'milk'], 'Spätzle mit Bergkäse und Röstzwiebeln.'],
    ['main', 'Sauerbraten', 17.9, 'omnivore', ['celery', 'gluten'], 'Marinierter Rinderbraten mit Rotkohl.'],
    ['main', 'Bratkartoffeln mit Spiegelei', 9.9, 'vegetarian', ['egg'], 'Knusprige Bratkartoffeln mit zwei Spiegeleiern.'],
    ['main', 'Rotkohl-Gemüsepfanne', 11.5, 'vegan', [], 'Gebratener Rotkohl mit Äpfeln und Kartoffeln.'],
    ['dessert', 'Apfelstrudel', 6.5, 'vegetarian', ['gluten', 'milk', 'nuts'], 'Warmer Apfelstrudel mit Vanillesauce.', { popular: true }],
    ['dessert', 'Schwarzwälder Kirschtorte', 6.9, 'vegetarian', ['gluten', 'milk', 'egg'], 'Schokoladenbiskuit mit Kirschen und Sahne.'],
    ['dessert', 'Kaiserschmarrn', 8.5, 'vegetarian', ['gluten', 'egg', 'milk'], 'Zerrissener Pfannkuchen mit Apfelmus.'],
    ['dessert', 'Rote Grütze', 5.5, 'vegan', [], 'Beerenkompott mit Vanillesauce.'],
  ]),
  ...build('burger-barn', [
    ['starter', 'Buffalo Wings', 8.9, 'omnivore', ['celery', 'milk'], 'Scharfe Hähnchenflügel mit Blauschimmel-Dip.'],
    ['starter', 'Loaded Fries', 7.5, 'omnivore', ['milk'], 'Pommes mit Käsesauce und Bacon.'],
    ['starter', 'Caesar Salad', 8.5, 'omnivore', ['gluten', 'egg', 'fish', 'milk'], 'Romanasalat mit Parmesan, Croutons und Caesar-Dressing.'],
    ['starter', 'Onion Rings', 5.9, 'vegetarian', ['gluten', 'egg', 'milk'], 'Frittierte Zwiebelringe mit BBQ-Dip.'],
    ['soup', 'Clam Chowder', 7.9, 'omnivore', ['shellfish', 'milk', 'gluten'], 'Cremige Muschelsuppe nach Neuengland-Art.'],
    ['soup', 'Chili con Carne', 8.5, 'omnivore', [], 'Rinderhack mit Bohnen und Chili.'],
    [
      'main', 'Classic Cheeseburger', 12.9, 'omnivore', ['gluten', 'milk', 'egg', 'sesame'], 'Rindfleisch-Patty, Cheddar, Salat und Burger-Sauce.',
      { popular: true, options: [opt('patty', 'Extra Patty', 3), opt('bacon', 'Bacon', 1.5)] },
    ],
    ['main', 'BBQ Ribs', 18.9, 'omnivore', [], 'Langsam gegarte Schweinerippchen mit BBQ-Sauce.'],
    ['main', 'Pulled Pork Sandwich', 13.5, 'omnivore', ['gluten', 'milk'], 'Zartes Pulled Pork im Brioche mit Coleslaw.'],
    ['main', 'Veggie Burger', 12.5, 'vegetarian', ['gluten', 'egg', 'sesame', 'soy'], 'Gemüse-Patty mit Avocado und Tomate.'],
    ['main', 'Vegan Bowl', 11.9, 'vegan', ['soy'], 'Reis, Bohnen, Avocado und geröstete Süßkartoffeln.'],
    ['main', 'Fried Chicken', 14.5, 'omnivore', ['gluten', 'milk', 'egg'], 'Knusprig frittiertes Hähnchen mit Coleslaw.'],
    ['main', 'Mac and Cheese', 10.9, 'vegetarian', ['gluten', 'milk'], 'Überbackene Makkaroni mit Cheddarsauce.'],
    ['main', 'Poke Bowl', 14.9, 'omnivore', ['fish', 'soy', 'sesame'], 'Lachs, Reis, Edamame und Avocado.'],
    ['dessert', 'Apple Pie', 5.9, 'vegetarian', ['gluten', 'milk'], 'Warmer Apfelkuchen mit Vanilleeis.'],
    ['dessert', 'New York Cheesecake', 6.5, 'vegetarian', ['gluten', 'milk', 'egg'], 'Cremiger Käsekuchen mit Beerensauce.'],
    ['dessert', 'Brownie', 5.9, 'vegetarian', ['gluten', 'milk', 'egg', 'nuts'], 'Warmer Schokoladenbrownie mit Walnüssen.'],
    ['dessert', 'Milkshake', 5.5, 'vegetarian', ['milk'], 'Vanille-, Schoko- oder Erdbeer-Milchshake.'],
  ]),
]
