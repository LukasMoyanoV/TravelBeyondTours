"""Catalog publication and localized copy. Existing tours remain visible."""
from alembic import op
import sqlalchemy as sa

revision = 'e27c69c5a410'
down_revision = 'c4f81a2d0b93'
branch_labels = None
depends_on = None

TRANSLATIONS = {
    'Patagonia Austral': {'en': {'name': 'Southern Patagonia', 'description': 'Landscapes, glaciers and parks in the far south.'}, 'pt': {'name': 'Patagônia Austral', 'description': 'Paisagens, geleiras e parques do extremo sul.'}},
    'Desierto de Atacama': {'en': {'name': 'Atacama Desert', 'description': 'Desert landscapes, salt flats and night skies.'}, 'pt': {'name': 'Deserto do Atacama', 'description': 'Deserto, salares e observação do céu noturno.'}},
    'Torres del Paine': {'en': {'name': 'Torres del Paine', 'description': 'Scenic routes and nature in Chilean Patagonia.'}, 'pt': {'name': 'Torres del Paine', 'description': 'Rotas cênicas e natureza na Patagônia chilena.'}},
    'Archipiélago de Chiloé': {'en': {'name': 'Chiloé Archipelago', 'description': 'Islands, stilt houses, historic churches and local cuisine.'}, 'pt': {'name': 'Arquipélago de Chiloé', 'description': 'Ilhas, palafitas, igrejas históricas e gastronomia local.'}},
    'Salar de Uyuni': {'en': {'name': 'Uyuni Salt Flats', 'description': 'Bolivian highlands and salt flat scenery.'}, 'pt': {'name': 'Salar de Uyuni', 'description': 'Altiplano boliviano e paisagens do salar.'}},
    'Cusco y Valle Sagrado': {'en': {'name': 'Cusco and the Sacred Valley', 'description': 'Andean heritage and cultural experiences in Peru.'}, 'pt': {'name': 'Cusco e Vale Sagrado', 'description': 'Patrimônio andino e experiências culturais no Peru.'}},
    'Cataratas del Iguazú': {'en': {'name': 'Iguazu Falls', 'description': 'Trails and waterfall views between Argentina and Brazil.'}, 'pt': {'name': 'Cataratas do Iguaçu', 'description': 'Trilhas e vistas das cataratas entre Argentina e Brasil.'}},
}

def upgrade():
    op.add_column('tours', sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column('tours', sa.Column('translations', sa.JSON(), nullable=False, server_default=sa.text("'{}'")))
    table = sa.table('tours', sa.column('name', sa.String()), sa.column('translations', sa.JSON()))
    for name, copy in TRANSLATIONS.items():
        op.execute(table.update().where(table.c.name == name).values(translations=copy))
    op.alter_column('tours', 'is_active', server_default=None)
    op.alter_column('tours', 'translations', server_default=None)

def downgrade():
    op.drop_column('tours', 'translations')
    op.drop_column('tours', 'is_active')
